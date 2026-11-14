/** Route Unity subagents based on the invoking OpenCode session model. */
import { tool } from '@opencode-ai/plugin'

type Mode = 'qwen' | 'selected' | 'unknown'

function classify(provider: string, model: string): Mode {
  if (!provider || !model) return 'unknown'
  if (provider.toLowerCase() === 'ollama' && /^qwen(?:3(?:-coder|-vl)?|[-:])/.test(model.toLowerCase())) return 'qwen'
  return 'selected'
}

export default {
  id: 'unity-native-model-routing',
  setup: async ({ client }: { client: any }) => ({
    tool: {
      unity_model_route: tool({
        description: 'Read the invoking session model and select safe Unity subagent routing. Fail closed when the model cannot be verified.',
        args: {},
        async execute(_args, context) {
          let provider = ''
          let model = ''
          try {
            const response = await client.session.messages({ path: { id: context.sessionID } })
            const messages = response.data ?? []
            const current = messages.find((m: any) => m.info?.id === context.messageID)
            // Do not use a different assistant message as authority if the invoking message exists.
            const candidates = current ? [current] : [...messages].reverse().filter((m: any) => m.info?.role === 'assistant')
            for (const m of candidates) {
              const info = m.info ?? {}
              const mod = info.model ?? {}
              provider = info.providerID ?? mod.providerID ?? ''
              model = info.modelID ?? mod.modelID ?? ''
              if (provider && model) break
            }
          } catch (e) {
            return JSON.stringify({ mode: 'unknown', allowQwenDelegation: false, reason: 'Could not read session model', error: String(e) })
          }
          const mode = classify(provider, model)
          return JSON.stringify({
            mode, provider, model,
            allowQwenDelegation: mode === 'qwen',
            planningAgent: mode === 'qwen' ? 'unity-qwen-planner' : null,
            implementationAgent: mode === 'qwen' ? 'unity-qwen-assembler' : null,
            rule: mode === 'qwen'
              ? 'Delegate serially using native subagent tools; no concurrent agents'
              : 'Preserve the selected model; do not invoke fixed-Qwen agents'
          })
        }
      })
    }
  })
}
