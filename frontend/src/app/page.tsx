import { Workspace } from "@/components/workspace/Workspace";
import { WorkspaceProvider } from "@/state/WorkspaceProvider";

/**
 * Workspace entry point.
 *
 * Stays a thin server component (frontend-plan.md §7.4): it renders the client
 * WorkspaceProvider + Workspace. All interactivity (React Flow, the store,
 * event handlers, API calls) lives in client components beneath it.
 */
export default function HomePage() {
  return (
    <WorkspaceProvider>
      <Workspace />
    </WorkspaceProvider>
  );
}
