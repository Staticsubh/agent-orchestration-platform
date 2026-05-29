/**
 * Public API client entry point.
 *
 * The typed client now lives under `lib/api/` (frontend-plan.md §7). This
 * file re-exports the stable surface so callers can import from one place:
 *
 *   import { interpretDiagram, generatePrompt, getApiBaseUrl } from "@/lib/api-client";
 */

export { getApiBaseUrl } from "./api/http";
export {
  interpretDiagram,
  generatePrompt,
  ENDPOINTS,
  type RequestOptions,
} from "./api/endpoints";
