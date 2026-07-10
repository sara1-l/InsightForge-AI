import { FolderKanban } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { DeleteDialog, toast } from "@/components/feedback";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardTitle,
} from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { CardGridSkeleton, EmptyState, PageHeader } from "@/design-system";
import { useCreateProject, useDeleteProject, useProjects } from "@/features/projects/hooks";
import { getErrorMessage } from "@/lib/api-client";
import { formatShortDate } from "@/lib/utils";

export function ProjectsPage() {
  const { data, isLoading, error } = useProjects();
  const createProject = useCreateProject();
  const deleteProject = useDeleteProject();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [dialogOpen, setDialogOpen] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<{ id: string; name: string } | null>(null);

  async function handleCreate() {
    setFormError(null);
    try {
      await createProject.mutateAsync({
        name,
        description: description || undefined,
      });
      setName("");
      setDescription("");
      setDialogOpen(false);
      toast.success("Project created", `"${name}" is ready to use.`);
    } catch (err) {
      setFormError(getErrorMessage(err));
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget) return;
    try {
      await deleteProject.mutateAsync(deleteTarget.id);
      toast.success("Project deleted", `"${deleteTarget.name}" and its documents were removed.`);
      setDeleteTarget(null);
    } catch (err) {
      toast.error("Could not delete project", getErrorMessage(err));
    }
  }

  return (
    <div className="space-y-5">
      <PageHeader
        title="Research Projects"
        description="Organize documents, conversations, and insights by project."
        actions={
          <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
            <DialogTrigger asChild>
              <Button>Create project</Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Create research project</DialogTitle>
                <DialogDescription>Name your project to start uploading documents.</DialogDescription>
              </DialogHeader>
              <div className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="projectName">Name</Label>
                  <Input
                    id="projectName"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Market analysis Q2"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="projectDescription">Description</Label>
                  <Input
                    id="projectDescription"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Optional"
                  />
                </div>
                {formError && <p className="text-sm text-destructive">{formError}</p>}
                <Button
                  onClick={handleCreate}
                  disabled={!name.trim() || createProject.isPending}
                  className="w-full"
                >
                  {createProject.isPending ? "Creating..." : "Create project"}
                </Button>
              </div>
            </DialogContent>
          </Dialog>
        }
      />

      {isLoading && <CardGridSkeleton count={6} />}
      {error && <p className="text-destructive">{getErrorMessage(error)}</p>}

      {!isLoading && data?.items.length === 0 && (
        <EmptyState
          icon={FolderKanban}
          title="No projects yet"
          description="Create your first project to start uploading documents and organizing research."
          action={<Button onClick={() => setDialogOpen(true)}>Create your first project</Button>}
        />
      )}

      <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
        {data?.items.map((project) => (
          <Card key={project.id} variant="interactive" hoverable animateOnMount padding="sm">
            <CardContent className="flex flex-col gap-3 p-0">
              <div className="flex items-start gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-[var(--radius-md)] bg-muted/70 text-secondary">
                  <FolderKanban className="h-4 w-4" />
                </div>
                <div className="min-w-0 flex-1">
                  <CardTitle className="text-base">
                    <Link to={`/projects/${project.id}`} className="hover:text-secondary">
                      {project.name}
                    </Link>
                  </CardTitle>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    Updated {formatShortDate(project.updated_at)}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Button variant="outline" size="sm" asChild className="flex-1">
                  <Link to={`/projects/${project.id}`}>Open</Link>
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setDeleteTarget({ id: project.id, name: project.name })}
                  disabled={deleteProject.isPending}
                  className="text-destructive hover:bg-destructive/10 hover:text-destructive"
                >
                  Delete
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <DeleteDialog
        open={!!deleteTarget}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null);
        }}
        title="Delete project"
        itemName={deleteTarget?.name}
        description={
          deleteTarget
            ? `Are you sure you want to delete “${deleteTarget.name}” and all its documents? This action cannot be undone.`
            : undefined
        }
        loading={deleteProject.isPending}
        onConfirm={handleConfirmDelete}
      />
    </div>
  );
}
