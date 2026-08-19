/** Schemas Zod dos contratos da API. Os tipos saem do schema, nunca duplicados. */
import { z } from 'zod'

export const accountSchema = z.object({
  id: z.string(),
  label: z.string(),
  data_dir: z.string(),
  email: z.string().nullable(),
  display_name: z.string().nullable(),
  organization_uuid: z.string().nullable(),
  seat_tier: z.string().nullable(),
  billing_type: z.string().nullable(),
  is_auto_detected: z.boolean(),
  available: z.boolean(),
})

export const tokenUsageSchema = z.object({
  input_tokens: z.number(),
  output_tokens: z.number(),
  cache_write_tokens: z.number(),
  cache_write_5m_tokens: z.number(),
  cache_write_1h_tokens: z.number(),
  cache_read_tokens: z.number(),
  thinking_tokens: z.number(),
  new_tokens: z.number(),
  total_input_tokens: z.number(),
  processed_tokens: z.number(),
})

export const costSchema = z.object({
  input_usd: z.number(),
  output_usd: z.number(),
  cache_write_usd: z.number(),
  cache_read_usd: z.number(),
  total_usd: z.number(),
})

export const toolStatSchema = z.object({ tool: z.string(), calls: z.number() })

export const dailyPointSchema = z.object({
  day: z.string(),
  new_tokens: z.number(),
  cache_read_tokens: z.number(),
  cost_usd: z.number(),
  api_calls: z.number(),
  sessions: z.number(),
  tasks: z.number(),
})

export const modelStatSchema = z.object({
  model: z.string(),
  display_name: z.string(),
  api_calls: z.number(),
  new_tokens: z.number(),
  output_tokens: z.number(),
  cost_usd: z.number(),
  pricing_known: z.boolean(),
})

export const projectStatSchema = z.object({
  project_path: z.string(),
  sessions: z.number(),
  new_tokens: z.number(),
  cost_usd: z.number(),
  api_calls: z.number(),
  last_activity: z.string().nullable(),
})

export const heatmapCellSchema = z.object({
  weekday: z.number(),
  hour: z.number(),
  api_calls: z.number(),
  new_tokens: z.number(),
})

export const sessionSummarySchema = z.object({
  session_id: z.string(),
  title: z.string().nullable(),
  project_path: z.string(),
  size_bytes: z.number(),
  started_at: z.string().nullable(),
  ended_at: z.string().nullable(),
  duration_seconds: z.number(),
  new_tokens: z.number(),
  cache_read_tokens: z.number(),
  processed_tokens: z.number(),
  cost_usd: z.number(),
  cache_savings_usd: z.number(),
  api_calls: z.number(),
  tasks: z.number(),
  peak_context_tokens: z.number(),
  peak_context_percent: z.number(),
  context_window: z.number(),
  models: z.array(z.string()),
  top_tools: z.array(toolStatSchema),
  git_branches: z.array(z.string()),
  has_unknown_pricing: z.boolean(),
})

export const overviewSchema = z.object({
  account_id: z.string(),
  usage: tokenUsageSchema,
  cost: costSchema,
  full_price_usd: z.number(),
  cache_savings_usd: z.number(),
  cache_read_ratio: z.number(),
  sessions: z.number(),
  api_calls: z.number(),
  tasks: z.number(),
  projects: z.number(),
  active_days: z.number(),
  first_activity: z.string().nullable(),
  last_activity: z.string().nullable(),
  total_duration_seconds: z.number(),
  avg_tokens_per_task: z.number(),
  avg_tokens_per_session: z.number(),
  avg_cost_per_task: z.number(),
  daily: z.array(dailyPointSchema),
  by_model: z.array(modelStatSchema),
  by_project: z.array(projectStatSchema),
  by_tool: z.array(toolStatSchema),
  by_effort: z.array(toolStatSchema),
  heatmap: z.array(heatmapCellSchema),
  top_sessions: z.array(sessionSummarySchema),
  unknown_pricing_models: z.array(z.string()),
})

export const taskSchema = z.object({
  index: z.number(),
  prompt_preview: z.string(),
  size_bytes: z.number(),
  started_at: z.string().nullable(),
  ended_at: z.string().nullable(),
  duration_seconds: z.number(),
  usage: tokenUsageSchema,
  cost: costSchema,
  api_calls: z.number(),
  tools_used: z.array(toolStatSchema),
  models_used: z.array(toolStatSchema),
})

export const contextPointSchema = z.object({
  timestamp: z.string().nullable(),
  call_index: z.number(),
  context_tokens: z.number(),
  context_percent: z.number(),
  new_tokens: z.number(),
  model: z.string().nullable(),
})

export const sessionDetailSchema = z.object({
  session_id: z.string(),
  title: z.string().nullable(),
  project_path: z.string(),
  project_slug: z.string(),
  size_bytes: z.number(),
  started_at: z.string().nullable(),
  ended_at: z.string().nullable(),
  duration_seconds: z.number(),
  usage: tokenUsageSchema,
  cost: costSchema,
  full_price_usd: z.number(),
  cache_savings_usd: z.number(),
  api_calls: z.number(),
  user_prompts: z.number(),
  sidechain_calls: z.number(),
  peak_context_tokens: z.number(),
  peak_context_percent: z.number(),
  context_window: z.number(),
  models_used: z.array(toolStatSchema),
  efforts_used: z.array(toolStatSchema),
  tools_used: z.array(toolStatSchema),
  git_branches: z.array(z.string()),
  cli_versions: z.array(z.string()),
  working_dirs: z.array(z.string()),
  unknown_pricing_models: z.array(z.string()),
  tasks: z.array(taskSchema),
  context_timeline: z.array(contextPointSchema),
})

export const modelPriceSchema = z.object({
  model: z.string(),
  display_name: z.string(),
  input_per_mtok: z.number(),
  output_per_mtok: z.number(),
  context_window: z.number(),
})

export const pricingSchema = z.object({
  reference_date: z.string(),
  cache_read_multiplier: z.number(),
  cache_write_5m_multiplier: z.number(),
  cache_write_1h_multiplier: z.number(),
  models: z.array(modelPriceSchema),
})

export const deleteOutcomeSchema = z.object({
  session_id: z.string(),
  bytes_freed: z.number(),
  moved_to_trash: z.boolean(),
  trash_id: z.string().nullable(),
  resume_broken: z.boolean(),
  removed_lines: z.number(),
})

export const trashedItemSchema = z.object({
  trash_id: z.string(),
  session_id: z.string(),
  project_slug: z.string(),
  account_id: z.string(),
  reason: z.string(),
  size_bytes: z.number(),
  deleted_at: z.string(),
  original_path: z.string(),
})

export const trashSchema = z.object({
  delete_enabled: z.boolean(),
  total_bytes: z.number(),
  items: z.array(trashedItemSchema),
})

export const purgeSchema = z.object({ bytes_freed: z.number() })

export const pluginSchema = z.object({
  key: z.string(),
  name: z.string(),
  marketplace: z.string(),
  version: z.string(),
  scope: z.string(),
  enabled: z.boolean(),
  description: z.string().nullable(),
  author: z.string().nullable(),
  homepage: z.string().nullable(),
  marketplace_repo: z.string().nullable(),
  installed_at: z.string().nullable(),
  last_updated: z.string().nullable(),
})

export const accountListSchema = z.array(accountSchema)
export const sessionListSchema = z.array(sessionSummarySchema)
export const pluginListSchema = z.array(pluginSchema)

export type Account = z.infer<typeof accountSchema>
export type TokenUsage = z.infer<typeof tokenUsageSchema>
export type Cost = z.infer<typeof costSchema>
export type ToolStat = z.infer<typeof toolStatSchema>
export type DailyPoint = z.infer<typeof dailyPointSchema>
export type ModelStat = z.infer<typeof modelStatSchema>
export type ProjectStat = z.infer<typeof projectStatSchema>
export type HeatmapCell = z.infer<typeof heatmapCellSchema>
export type SessionSummary = z.infer<typeof sessionSummarySchema>
export type Overview = z.infer<typeof overviewSchema>
export type Task = z.infer<typeof taskSchema>
export type ContextPoint = z.infer<typeof contextPointSchema>
export type SessionDetail = z.infer<typeof sessionDetailSchema>
export type Pricing = z.infer<typeof pricingSchema>
export type DeleteOutcome = z.infer<typeof deleteOutcomeSchema>
export type TrashedItem = z.infer<typeof trashedItemSchema>
export type Trash = z.infer<typeof trashSchema>
export type Plugin = z.infer<typeof pluginSchema>
