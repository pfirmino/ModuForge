import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { appendFile, mkdir, readFile, rename, writeFile } from "node:fs/promises";
import { homedir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const serverPath = fileURLToPath(new URL("../../tools/unity-prefab-mcp", import.meta.url));
const stateDirectory = join(process.env.XDG_STATE_HOME || join(homedir(), ".local", "state"), "opencode", "moduforge");

function promptText(content) {
  if (typeof content === "string") return content;
  return (content ?? []).filter((part) => part.type === "text").map((part) => part.text).join("\n");
}

// Forward only current-turn image attachments; never fetch remote URLs.
function imageAttachments(content) {
  if (!Array.isArray(content)) return [];
  const images = [];
  for (const part of content) {
    const mime = part.mediaType ?? part.mimeType ?? part.mime ?? "";
    if (part.type !== "image" && !(part.type === "file" && mime.startsWith("image/"))) continue;
    const value = part.image ?? part.data ?? part.url;
    const name = part.filename ?? part.name ?? "attached-image";
    if (value instanceof Uint8Array) {
      images.push({ name, data: Buffer.from(value).toString("base64") });
    } else if (value instanceof URL && value.protocol === "file:") {
      images.push({ name, path: fileURLToPath(value) });
    } else if (typeof value === "string") {
      if (value.startsWith("data:image/") && value.includes(";base64,")) {
        images.push({ name, data: value.split(";base64,", 2)[1] });
      } else if (value.startsWith("file:")) {
        images.push({ name, path: fileURLToPath(value) });
      } else if (value.startsWith("/") || value.startsWith("./") || value.startsWith("Assets/")) {
        images.push({ name, path: value });
      } else if (mime.startsWith("image/") && /^[A-Za-z0-9+/=]+$/.test(value)) {
        images.push({ name, data: value });
      } else images.push({ name, unsupported: true });
    } else images.push({ name, unsupported: true });
  }
  return images;
}

function admittedImages(files) {
  const images = [];
  for (const file of files ?? []) {
    const uri = file.uri ?? file.url ?? "";
    const mime = file.mime ?? file.mimeType ?? file.mediaType ?? "";
    const name = file.filename ?? file.name ?? "attached-image";
    if (!mime.startsWith("image/") && !/^data:image\//i.test(uri) &&
        !/\.(png|jpe?g|webp)(?:$|[?#])/i.test(uri)) continue;
    if (uri.startsWith("file:")) images.push({ name, path: fileURLToPath(uri) });
    else if (/^data:image\/[^;]+;base64,/i.test(uri)) images.push({ name, data: uri.split(";base64,", 2)[1] });
    else if (uri.startsWith("/") || uri.startsWith("./")) images.push({ name, path: uri });
    else images.push({ name, unsupported: true });
  }
  return images;
}

function callRouter(directory, brief, context, approvedDesign, attachments = []) {
  const env = { ...process.env, PWD: directory, MODUFORGE_OPENCODE_BIN: process.execPath };
  delete env.MODUFORGE_WORKFLOW_BRIEF;
  delete env.MODUFORGE_REUSE_SCRIPTS;
  delete env.MODUFORGE_REUSE_SCENE;
  return new Promise((resolve, reject) => {
    const child = spawn(serverPath, ["--router"], {
      cwd: directory,
      env,
      stdio: ["pipe", "pipe", "pipe"],
      timeout: 4_200_000,
    });
    let stdout = "";
    let stderr = "";
    child.stdout.setEncoding("utf8").on("data", (chunk) => { stdout += chunk; });
    child.stderr.setEncoding("utf8").on("data", (chunk) => { stderr += chunk; });
    child.stdin.on("error", reject);
    child.on("error", reject);
    child.on("close", (code, signal) => {
      if (code !== 0) {
        reject(new Error(`Unity router stopped (${signal ?? code}): ${stderr.trim().slice(-1500)}`));
        return;
      }
      try {
        const reply = JSON.parse(stdout);
        const text = reply.result?.content?.[0]?.text;
        if (reply.error || reply.result?.isError || !text) {
          resolve({ error: text || reply.error?.message || "Unity router returned no receipt." });
        } else {
          resolve(JSON.parse(text));
        }
      } catch (error) {
        reject(error);
      }
    });
    child.stdin.end(JSON.stringify({
      jsonrpc: "2.0", id: 1, method: "tools/call",
      params: { name: "route", arguments: { brief, context, ...(approvedDesign ? { approved_design: approvedDesign } : {}), ...(attachments.length ? { attachments } : {}) } },
    }) + "\n");
  });
}

async function routeOnce(key, directory, brief, context, approvedDesign, attachments) {
  await mkdir(stateDirectory, { recursive: true, mode: 0o700 });
  const claim = join(stateDirectory, `${key}.started`);
  const receipt = join(stateDirectory, `${key}.json`);
  try {
    await writeFile(claim, "", { flag: "wx", mode: 0o600 });
  } catch (error) {
    if (error.code !== "EEXIST") throw error;
    try {
      return { receipt, result: JSON.parse(await readFile(receipt, "utf8")) };
    } catch (readError) {
      if (readError.code !== "ENOENT") throw readError;
      return { receipt, result: { error: "This Unity request was already started. Its receipt is pending or the run was interrupted." } };
    }
  }

  let result;
  try {
    result = await callRouter(directory, brief, context, approvedDesign, attachments);
  } catch (error) {
    result = { error: error.message };
  }
  const temporary = `${receipt}.tmp`;
  await writeFile(temporary, JSON.stringify(result, null, 2) + "\n", { mode: 0o600 });
  await rename(temporary, receipt);
  return { receipt, result };
}

function blockerResponse(model, message) {
  const id = `chatcmpl-${createHash("sha256").update(message).digest("hex").slice(0, 24)}`;
  const chunk = (delta, reason) => `data: ${JSON.stringify({
    id, object: "chat.completion.chunk", created: Math.floor(Date.now() / 1000),
    model, choices: [{ index: 0, delta, finish_reason: reason }],
  })}\n\n`;
  return new Response(
    chunk({ role: "assistant", content: message }, null) + chunk({}, "stop") + "data: [DONE]\n\n",
    { headers: { "Content-Type": "text/event-stream" } },
  );
}

export default {
  id: "moduforge-orchestrator",
  async setup(ctx) {
    await ctx.mcp.transform((editor) => {
      for (const name of ["unity_prefab", "unity_scene", "unity_router"]) {
        if (!editor.get(name)) continue;
        editor.update(name, (server) => {
          if (server.type === "local" && server.command[0] === "unity-prefab-mcp") {
            server.command = [serverPath, ...server.command.slice(1)];
          }
        });
      }
    });
    const verifiedBlockers = new Map();
    await ctx.session.hook("prompt", (event) => {
      const attachments = admittedImages(event.prompt.files);
      if (attachments.length) {
        event.metadata = { ...event.metadata, moduforgeReferenceAttachments: attachments };
      }
    });
    const specialistBriefs = new Map([
      ["unity-sculta", /\bsculta\b/i],
      ["unity-object-prototyping", /^(?:place a prototype named|create a shared)\b/i],
      ["unity-sound-designer", /^configure prototype sound\b(?!.*\bthrough\b)/i],
      ["unity-sound-mixer", /^configure prototype sound\b.*\bthrough\b/i],
      ["unity-vfx-material", /^configure prototype (?:particles|material|shader pulse)\b/i],
      ["unity-animator", /^configure prototype vertical animation\b/i],
    ]);
    const routedAgent = (agent) => agent === "unity-orchestrator" || specialistBriefs.has(agent);
    await ctx.session.hook("http.response", (event) => {
      const auditPath = process.env.MODUFORGE_USAGE_JSONL;
      if (auditPath && event.response.headers.get("content-type")?.includes("text/event-stream")) {
        // Observe only usage metadata without draining the model's own stream.
        void event.response.clone().text().then(async (body) => {
          for (const row of body.split("\n")) {
            if (!row.startsWith("data: {")) continue;
            const frame = JSON.parse(row.slice(6));
            if (!frame.usage) continue;
            await appendFile(auditPath, JSON.stringify({
              source: "opencode", kind: event.kind, agent: event.agent,
              input: frame.usage.prompt_tokens, output: frame.usage.completion_tokens,
            }) + "\n");
          }
        }).catch(() => {});
      }
      if (!routedAgent(event.agent) || event.kind !== "primary") return;
      const message = verifiedBlockers.get(event.sessionID);
      if (!message) return;
      verifiedBlockers.delete(event.sessionID);
      void event.response.body?.cancel().catch(() => {});
      event.response = blockerResponse(event.model.id, message);
    }, { providerID: "ollama" });
    await ctx.session.hook("context", async (event) => {
      if (!routedAgent(event.agent) || process.env.MODUFORGE_PROGRAMMING_BRIEF !== undefined) return;
      const users = event.messages.filter((message) => message.role === "user");
      const latest = users.at(-1);
      const attachments = latest?.metadata?.moduforgeReferenceAttachments ?? imageAttachments(latest?.content);
      const brief = promptText(latest?.content) || (attachments.length ? "Interpret the attached reference image." : "");
      if (!latest?.id || !brief.trim()) return;

      // Direct turns run the router once here. Keep the reporting model from issuing a second mutation.
      for (const tool of Object.keys(event.tools)) delete event.tools[tool];
      const specialist = specialistBriefs.get(event.agent);
      if (specialist && !specialist.test(brief.trim().replace(/^["']/,""))) {
        const message = "This specialist needs a supported brief within its assigned domain.";
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: message });
        return;
      }
      const directory = ctx.location.directory;
      const key = createHash("sha256").update(JSON.stringify([directory, event.sessionID, latest.id])).digest("hex");
      let approvedDesign;
      let context = users.slice(-4, -1).map((message) => promptText(message.content)).join("\n").slice(-3500);
      // Carry forward actual kickoff receipts rather than asking the model to reconstruct earlier decisions.
      for (const user of users.slice(0, -1).reverse()) {
        const previousKey = createHash("sha256").update(JSON.stringify([directory, event.sessionID, user.id])).digest("hex");
        try {
          const previous = JSON.parse(await readFile(join(stateDirectory, `${previousKey}.json`), "utf8"));
          if (previous.route !== "kickoff") continue;
          if (previous.ready === true) approvedDesign = { answers: previous.answers, receipt: previousKey };
          const answers = Object.entries(previous.answers ?? {}).map(([name, value]) => `${name.replaceAll("_", " ")}: ${value}`);
          context = [previous.ready ? "Project kickoff confirmed" : "Project kickoff pending", ...answers, context].join("\n");
          break;
        } catch (error) {
          if (error.code !== "ENOENT") break;
        }
      }
      let routed;
      try {
        await ctx.permission.assert?.({
          sessionID: event.sessionID, agent: event.agent,
          action: "unity_router_route", resources: [directory],
        });
        routed = await routeOnce(key, directory, brief, context, approvedDesign, attachments);
      } catch (error) {
        routed = { result: { error: error.message } };
      }
      verifiedBlockers.delete(event.sessionID);
      if (routed.result.route === "prefab_reference_wiring") {
        const result = routed.result.result;
        const message = result.verified
          ? `Verified prefab component reference on ${result.prefab}, field ${result.field}.`
          : "Prefab reference wiring failed.";
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified wiring result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "live_programming") {
        const result = routed.result.result;
        const message = result.verified
          ? `Local programmer authored and compiled ${result.published_script} in the designated Unity Editor. Evidence: ${result.evidence}`
          : `Live programming stopped: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified programming result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "projected_sprite") {
        const result = routed.result;
        const message = result.verified ? `Verified 2D projection: ${result.prefab}. Evidence: ${result.evidence}` : `2D projection stopped: ${result.reason ?? result.stage}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified projection result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "visual_calibration") {
        const result = routed.result;
        const message = result.verified ? `Blind visual calibration completed: ${result.accepted ? "accepted" : "rejected"}. Evidence: ${result.evidence}` : `Visual calibration stopped: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this local visual calibration result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "reference_reconstruction") {
        const result = routed.result;
        const message = result.verified ? `Reference reconstructed and verified in ${result.scene}. Evidence: ${result.evidence}` : `Reference reconstruction stopped at ${result.stage}: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified reference reconstruction result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "reference_assembly") {
        const result = routed.result;
        const message = result.verified ? `Reference scene verified. Evidence: ${result.evidence}` : `Reference assembly stopped at ${result.stage}: ${result.reason ?? result.review?.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified reference assembly result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "reference_modeling") {
        const result = routed.result;
        const message = result.verified
          ? `Reference assets verified: ${result.assets.length} object records. Evidence: ${result.evidence}`
          : `Reference modeling stopped at ${result.stage}: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified reference-modeling result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "reference_image") {
        const result = routed.result;
        const message = result.verified
          ? `Reference image interpreted: ${result.dimension}, ${result.projection}, ${result.objects} objects. Verified scene specification: ${result.specification}. Modeling and scene assembly remain pending. Evidence: ${result.evidence}`
          : `Reference image interpretation stopped at ${result.stage}: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified reference-image result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "rig_replacement") {
        const result = routed.result;
        const message = result.verified
          ? `Humanoid replacement verified: ${result.scene}. Evidence: ${result.evidence}`
          : `Humanoid replacement stopped at ${result.stage}: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified humanoid replacement result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "visual_swap") {
        const result = routed.result;
        const message = result.verified
          ? `Visual replacement verified: ${result.output}. Evidence: ${result.evidence}`
          : `Visual replacement stopped at ${result.stage}: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified visual replacement result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "asset_replacement") {
        const result = routed.result;
        const message = result.verified
          ? `Asset replacement verified: ${result.prefab}. Evidence: ${result.evidence}`
          : `Asset replacement stopped at ${result.stage}: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified asset replacement result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "m7_workflow") {
        const result = routed.result;
        const message = result.verified
          ? `M7 mixed game verified: ${result.scene}; ${result.requirements_passed} game design requirements. Evidence: ${result.evidence}`
          : `M7 workflow stopped at ${result.stage}: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified M7 result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "sculta_refinement_physics") {
        const result = routed.result;
        const message = result.verified
          ? `Source and refined variant passed actual Play Mode physics comparison. Evidence: ${result.evidence}`
          : `Sculta refinement physics stopped at ${result.stage}: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified physics result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "sculta_composite") {
        const result = routed.result;
        const message = result.verified
          ? `Sculta prop and URP environment completed: ${result.prefab}, ${result.scene}. Evidence: ${result.evidence}`
          : `Sculta environment workflow stopped at ${result.stage}: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified integrated result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "sculta_refinement") {
        const result = routed.result;
        const message = result.verified
          ? `Sculta geometry refinement passed: ${result.prefab}. Source preserved: ${result.sourcePreserved}. Evidence: ${result.evidence}`
          : `Sculta refinement stopped at ${result.stage}: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified refinement result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "environment_scene") {
        const result = routed.result;
        const message = result.verified
          ? `URP environment passed saved scene, bake, postprocessing and local visual verification: ${result.scene}. Evidence: ${result.evidence}`
          : `URP environment stopped at ${result.stage}: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified environment result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "sculta_workbench") {
        const result = routed.result;
        const message = result.verified
          ? `Sculta prop passed strict mesh and visual review. Model: ${result.model}. Preview: ${result.preview}. ${result.unity ? "Unity prefab: " + result.unity.prefab + ". " : ""}Evidence: ${result.evidence}`
          : `Sculta modeling stopped at ${result.stage}: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified Sculta result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "game_design_workflow") {
        const result = routed.result;
        const message = result.verified
          ? `Game-design workflow completed in ${result.scene}. Verified ${result.requirements_passed} requirements. Evidence: ${result.evidence}`
          : `Game-design workflow stopped at ${result.stage}: ${result.reason}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified game-design result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "m6_workflow") {
        const result = routed.result;
        const completed = result.stages.filter(stage => stage.status === "passed").map(stage => stage.stage).join(", ");
        const message = result.verified
          ? `Completed the integrated workflow in ${result.scene}. Verified stages: ${completed}. Evidence: ${result.evidence || "unavailable"}.`
          : `Integrated workflow stopped at ${result.stage}. Completed stages: ${completed || "none"}. ${result.reason} Evidence: ${result.evidence || "unavailable"}.${result.checkpoint ? ` Checkpoint: ${result.checkpoint}.` : ""}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified workflow result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "audio_scene") {
        const result = routed.result;
        const message = result.verified
          ? `Saved ${result.scene}. Verified music and all pointer-triggered effects in Play Mode. ${result.distinct_mixer_groups ? "Separate mixer groups verified." : "Existing shared mixer group used; independent source levels configured."} Evidence: ${result.evidence}`
          : `Interactive audio stopped at ${result.stage}. ${result.reason} Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified audio scene result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "m5_scene_specialist") {
        const result = routed.result;
        const message = result.verified
          ? `Configured ${result.operation} in ${result.scene}, saved it and passed the focused Play Mode check. Evidence: ${result.evidence}`
          : `Prototype ${result.operation} stopped at ${result.stage}. ${result.reason} Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified specialist result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "grid_visual_review") {
        const result = routed.result;
        const message = result.verified
          ? `Verified ${result.prefab} visually under ${result.pipeline.name}. Prefab unchanged. Evidence: ${result.evidence}`
          : `Visual review stopped at ${result.stage}. ${result.reason} Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified grid review result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "grid_prototype") {
        const result = routed.result;
        const message = result.verified
          ? `${result.reused ? "Reused" : "Generated"} matching 3D and 2D grayboxes, passed both Qwen-VL proportion checks, and verified both scene instances. Evidence: ${result.evidence}`
          : `Grid prototype stopped at ${result.stage}. ${result.reason} Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified grid result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "object_prototype") {
        const result = routed.result;
        const message = result.verified
          ? `${result.reused ? "Reused" : "Created and verified"} ${result.prefab} and saved a linked instance in ${result.scene}. Evidence: ${result.evidence}`
          : `Object prototyping stopped at ${result.stage}. ${result.reason} Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified prototype result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "scene_palette") {
        const result = routed.result;
        const message = result.verified
          ? `Copied ${result.assigned} sprite colors from ${result.source} into distinct materials in ${result.target}. ${result.opened ? "Opened the target scene. " : ""}Verified the saved materials. Evidence: ${result.evidence}`
          : `Palette transfer stopped at ${result.stage}. ${result.reason} Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified palette result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "m4_prototype") {
        const result = routed.result;
        const message = result.verified
          ? `${result.replay ? "Replayed" : "Created"} ${result.target} and passed ${result.savedChecks} saved checks plus the Play Mode interaction suite. Evidence: ${result.evidence}`
          : `M4 stopped at ${result.stage}. ${result.reason} Outputs: ${result.outputPresent.join(", ") || "none"}. Evidence: ${result.evidence}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified prototype result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "playable_slice_build") {
        const result = routed.result;
        const message = result.verified
          ? `Created ${result.target}, passed ${result.savedChecks} saved checks, and verified movement, jump, camera follow, and exit victory in Play Mode.`
          : `M3 stopped at ${result.stage}. ${result.reason} [${result.errorCode}] ${result.executed || result.outputPresent ? "The disposable scene exists." : "No scene was created."}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this capability result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "playable_slice_preflight") {
        const result = routed.result.result;
        const message = result.passed
          ? `Playable-slice preflight passed for ${result.assets.length} assets. Unity made no scene changes.`
          : ["Playable-slice preflight blocked assembly.", ...result.failures.map((failure) => `- ${failure}`)].join("\n");
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified preflight result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "module_assembly") {
        const receipt = routed.result;
        const observed = new Map((receipt.failedBindings ?? []).map((binding) => [binding.check, binding]));
        const failures = Object.entries((receipt.executed ? receipt.saved : receipt.preflight)?.checks ?? {})
          .filter(([, passed]) => !passed)
          .map(([check]) => {
            const binding = observed.get(check);
            if (!binding) return `- ${check}`;
            const show = (value) => value == null ? "empty or unavailable" : value.path ?? value.type ?? "assigned";
            return `- ${check} expected ${show(binding.expected)} and found ${show(binding.actual)}.`;
          });
        const heading = receipt.verified
          ? `Created and verified ${receipt.target} using ${receipt.contract}.`
          : receipt.executed ? "The disposable copy was created but did not pass saved-state verification."
            : "No assembly changes were made.";
        const details = receipt.reason ?? receipt.preflight?.unavailable;
        const message = [heading, details, ...failures].filter(Boolean).join("\n");
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified module result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "ability_registration") {
        const verified = routed.result.result;
        const state = verified.changed ? "Registered" : "Already registered";
        const message = `${state} ${verified.moduleType} on ${verified.target} in ${verified.asset}. Unity verified one matching manager slot.`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this registration result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "host_preflight") {
        const lines = (routed.result.hostChecks ?? []).flatMap((check) => [
          check.target ? `Unity checked ${check.target} in ${check.asset}: ${check.status}.` : check.reason,
          ...(check.violations ?? []),
        ]).filter(Boolean);
        const message = ["Assembly stopped before any changes.", ...lines, routed.result.reason].join("\n");
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this host preflight result exactly: ${message}` });
        return;
      }
      if (routed.result.route === "game_design") {
        const result = routed.result.result;
        const decisions = Object.entries(result.proposed_answers ?? {}).map(([field, value]) =>
          `- ${field.replaceAll("_", " ")}: ${value}`).join("\n");
        const missing = Object.values(result.missing_design ?? {}).map(value => `- ${value}`).join("\n");
        const status = result.design_complete
          ? "Draft foundation covers every mandatory decision. Owner approval and measurable acceptance contract remain required."
          : `Draft foundation has missing or inconsistent decisions:\n${missing}`;
        const message = `${result.report}\n\nProposed design decisions\n${decisions}\n\n${status}`;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return the game design specialist report: ${message}` });
        return;
      }
      if (routed.result.route === "kickoff") {
        const questions = Object.values(routed.result.questions);
        const kickoffMessage = questions.length
          ? `Before implementation, I need a few project decisions.\n\n${questions.map((question) => `- ${question}`).join("\n")}`
          : `Project kickoff is complete.\n\n${Object.entries(routed.result.answers)
              .map(([field, value]) => `- ${field.replaceAll("_", " ")} — ${value}`).join("\n")}`;
        const message = kickoffMessage + "\n\nRequired render pipeline: Universal Render Pipeline (URP).";
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this project kickoff result exactly: ${message}` });
        return;
      }
      const error = routed.result.error ?? "";
      if (error) {
        const message = "Workflow stopped: " + error;
        verifiedBlockers.set(event.sessionID, message);
        event.system.push({ type: "text", text: `Return this verified blocker exactly: ${message}` });
        return;
      }
      event.system.push({ type: "text", text: [
        "ModuForge executed guarded routing for the latest user message. Use the result below as evidence.",
        "For answer, answer the question without implying any project action. For clarify, ask a focused question.",
        "For a tool failure or missing verification, report the actual blocker. Never infer success from specialist prose.",
        "If a blocker was verified, state it directly and include its exact asset path or scene-local match count. Do not ask the user to repeat a completed check.",
        routed.result.result?.inspection_notice ?? "",
        "Report verified actions, compile results and limits. Do not claim any gameplay or Editor checks absent from the receipt.",
        `Receipt file: ${routed.receipt ?? "none"}`,
        JSON.stringify(routed.result).slice(0, 24000),
      ].join("\n") });
    }, { providerID: "ollama" });
  },
};
