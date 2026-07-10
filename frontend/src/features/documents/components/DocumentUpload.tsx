import { useRef, useState, type ChangeEvent } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useUploadDocument } from "@/features/documents/hooks";
import { getErrorMessage } from "@/lib/api-client";

interface DocumentUploadProps {
  projectId: string;
}

export function DocumentUpload({ projectId }: DocumentUploadProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [title, setTitle] = useState("");
  const [error, setError] = useState<string | null>(null);
  const uploadMutation = useUploadDocument(projectId);

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;

    setError(null);
    try {
      await uploadMutation.mutateAsync({ file, title: title || undefined });
      setTitle("");
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  return (
    <div className="space-y-4 rounded-lg border border-[var(--color-border)] p-4">
      <div>
        <h3 className="font-medium">Upload document</h3>
        <p className="text-sm text-[var(--color-muted-foreground)]">
          Supported formats: PDF, DOCX, TXT, CSV, XLSX
        </p>
      </div>
      <div className="space-y-2">
        <Label htmlFor="title">Title (optional)</Label>
        <Input
          id="title"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Defaults to filename"
        />
      </div>
      <div className="space-y-2">
        <Label htmlFor="file">File</Label>
        <Input
          id="file"
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.txt,.csv,.xlsx,.xls,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/vnd.ms-excel"
          onChange={handleFileChange}
          disabled={uploadMutation.isPending}
        />
      </div>
      {uploadMutation.isPending && (
        <p className="text-sm text-[var(--color-muted-foreground)]">Uploading...</p>
      )}
      {error && <p className="text-sm text-[var(--color-destructive)]">{error}</p>}
      <Button
        type="button"
        variant="outline"
        onClick={() => fileInputRef.current?.click()}
        disabled={uploadMutation.isPending}
      >
        Choose file
      </Button>
    </div>
  );
}
