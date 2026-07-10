import { apiClient } from "@/lib/api-client";
import type {
  Document,
  DocumentList,
  DocumentMetadata,
  DocumentTables,
  DocumentText,
  ProcessingLogList,
  ProcessingStatus,
} from "@/types/document";

export async function listDocuments(projectId: string): Promise<DocumentList> {
  const response = await apiClient.get<DocumentList>(
    `/api/v1/projects/${projectId}/documents`
  );
  return response.data;
}

export async function getDocument(projectId: string, documentId: string): Promise<Document> {
  const response = await apiClient.get<Document>(
    `/api/v1/projects/${projectId}/documents/${documentId}`
  );
  return response.data;
}

export async function uploadDocument(
  projectId: string,
  file: File,
  title?: string
): Promise<Document> {
  const formData = new FormData();
  formData.append("file", file);
  if (title) {
    formData.append("title", title);
  }
  const response = await apiClient.post<Document>(
    `/api/v1/projects/${projectId}/documents`,
    formData
  );
  return response.data;
}

export async function deleteDocument(projectId: string, documentId: string): Promise<void> {
  await apiClient.delete(`/api/v1/projects/${projectId}/documents/${documentId}`);
}

export async function downloadDocument(projectId: string, documentId: string): Promise<Blob> {
  const response = await apiClient.get(
    `/api/v1/projects/${projectId}/documents/${documentId}/download`,
    { responseType: "blob" }
  );
  return response.data;
}

export async function getDocumentText(
  projectId: string,
  documentId: string
): Promise<DocumentText> {
  const response = await apiClient.get<DocumentText>(
    `/api/v1/projects/${projectId}/documents/${documentId}/text`
  );
  return response.data;
}

export async function getDocumentTables(
  projectId: string,
  documentId: string
): Promise<DocumentTables> {
  const response = await apiClient.get<DocumentTables>(
    `/api/v1/projects/${projectId}/documents/${documentId}/tables`
  );
  return response.data;
}

export async function getDocumentMetadata(
  projectId: string,
  documentId: string
): Promise<DocumentMetadata> {
  const response = await apiClient.get<DocumentMetadata>(
    `/api/v1/projects/${projectId}/documents/${documentId}/metadata`
  );
  return response.data;
}

export async function getProcessingStatus(
  projectId: string,
  documentId: string
): Promise<ProcessingStatus> {
  const response = await apiClient.get<ProcessingStatus>(
    `/api/v1/projects/${projectId}/documents/${documentId}/processing-status`
  );
  return response.data;
}

export async function getProcessingLogs(
  projectId: string,
  documentId: string
): Promise<ProcessingLogList> {
  const response = await apiClient.get<ProcessingLogList>(
    `/api/v1/projects/${projectId}/documents/${documentId}/logs`
  );
  return response.data;
}
