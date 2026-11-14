/** Internal OpenCode routing guard. No child OpenCode processes or external shell model switching. */
import { tool } from '@opencode-ai/plugin'

type Mode = 'qwen' | 'selected' | 'unknown'
function classify(provider: string, model: string): Mode {
  if (!provider || !model) return 'unknown'
  // Only the explicitly configured local Ollama Qwen family enables Qwen routing.
  if (provider.toLowerCase() === 'ollama' && /^qwen(?:3(?:-coder|-vl)?|[-:])/.test(model.toLowerCase())) return 'qwen'
  return 'selected'
}
export default async function NativeModelRouting ({ client }: {client: any}) => ({
  tool: {
    unity_model_route: tool({
      description: 'Read the actual current OpenCode session model and authorize native subagent routing. Call once at the beginning of a milestone. Fail closed if model cannot be verified.',
      args: {},
      async execute(_args, context) {
        let provider = '', model = ''
        try {
          const response = await client.session.messages({path:{id:context.sessionID}})
          const messages = response.data ?? []
          // Prefer the actual invoking assistant message; do not trust an agent-supplied model string.
          const current = messages.find((m:any)=>m.info?.id===context.messageID)
          const candidates = current ? [current] : [...messages].reverse().filter((m:any)=>m.info?.role==='assistant')
          for (const m of candidates) {
            const info = m.info ?? {}
            const mod = info.model ?? {}
            provider = info.providerID ?? mod.providerID ?? ''
            model = info.modelID ?? mod.modelID ?? ''
            if (provider && model) break
          }
        } catch (e) {
          return JSON.stringify({mode:'unknown',allowQwenDelegation:false,reason:'Could not read session model; stay with selected model',error:String(e)})
        }
        const mode = classify(provider,model)
        return JSON.stringify({mode,provider,model,allowQwenDelegation:mode==='qwen',
          planningAgent:mode==='qwen'?'unity-qwen-planner':null,
          implementationAgent:mode==='qwen'?'unity-qwen-assembler':null,
          rule:mode==='qwen'?'Delegate serially with native Task tool; no concurrent agents':'Stay in primary selected model; do not invoke fixed-Qwen agents'})
      }
    })
  }
})
