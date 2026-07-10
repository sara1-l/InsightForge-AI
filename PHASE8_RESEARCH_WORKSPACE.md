# Phase 8 - Research Workspace & Knowledge Management

InsightForge AI now includes a workspace layer focused on research organization rather than AI quality. The RAG, embeddings, OCR, and retrieval pipelines were left unchanged.

## Architecture

Phase 8 adds a new workspace module around existing projects, documents, chat, and discovery data:

- `workspace_notes` for project, document, and AI-response notes
- `bookmarks` for chat responses, discovery results, documents, and search results
- `favorites` for pinned projects, documents, and discovery items
- `tags` and `tag_assignments` for searchable custom labels
- `reading_statuses` for document reading progress
- `activity_logs` for recent workspace actions

The backend exposes these through a new `workspace` API surface and keeps the new features separate from the AI pipeline.

## Database schema

Migration: `009_research_workspace`

Tables:

- `workspace_notes`
- `bookmarks`
- `favorites`
- `tags`
- `tag_assignments`
- `reading_statuses`
- `activity_logs`

Design decisions:

1. **Generic target enums** for bookmarks, favorites, and tag assignments allow one reusable system to support multiple resource types.
2. **Direct relationships** to projects/documents/chat messages are used where ownership and lifecycle matter.
3. **Activity logging** is append-only and lightweight so dashboards can render recent actions quickly.
4. **Reading status** is normalized into its own table instead of being embedded in document metadata because it is user-specific.

## API endpoints

### Project dashboard
- `GET /api/v1/projects/{project_id}/dashboard`
- `GET /api/v1/projects/{project_id}/activity`

### Notes
- `GET /api/v1/workspace/notes`
- `POST /api/v1/workspace/notes`
- `PATCH /api/v1/workspace/notes/{note_id}`
- `DELETE /api/v1/workspace/notes/{note_id}`

### Bookmarks
- `GET /api/v1/workspace/bookmarks`
- `POST /api/v1/workspace/bookmarks`
- `DELETE /api/v1/workspace/bookmarks/{bookmark_id}`

### Favorites
- `GET /api/v1/workspace/favorites`
- `POST /api/v1/workspace/favorites`
- `DELETE /api/v1/workspace/favorites/{favorite_id}`

### Tags
- `GET /api/v1/workspace/tags`
- `POST /api/v1/workspace/tags`
- `GET /api/v1/workspace/tag-assignments`
- `POST /api/v1/workspace/tag-assignments`
- `DELETE /api/v1/workspace/tag-assignments/{assignment_id}`

### Reading status
- `GET /api/v1/documents/{document_id}/reading-status`
- `PATCH /api/v1/documents/{document_id}/reading-status`

### Global search
- `GET /api/v1/workspace/search?q=...`

### Export
- `GET /api/v1/projects/{project_id}/export/notes`
- `GET /api/v1/workspace/export/bookmarks`
- `GET /api/v1/projects/{project_id}/export/metadata`

## Frontend pages

### Project dashboard
`ProjectDetailPage` was upgraded into a workspace dashboard with:

- metrics cards
- recent activity
- top tags
- project note editor
- tag manager
- existing document list

### Document workspace
`DocumentDetailPage` now includes a sidebar-oriented workspace experience:

- Summary
- Insights
- Chat
- Tables
- Notes
- Bookmarks
- Metadata
- Version

It also shows reading progress and document tags in the sidebar.

### New global pages
- `/workspace/bookmarks`
- `/workspace/search`

### Chat and discovery integration
- AI responses can be bookmarked and saved as notes
- Discovery results can be bookmarked
- Saved discovery searches can also be favorited

## UI decisions

1. **Markdown notes instead of a full WYSIWYG editor**
   - Supports bullets, checklists, code blocks, and tables immediately
   - Keeps storage simple and export-friendly
   - Avoids adding a heavy editor dependency midstream

2. **Auto-save with debounce**
   - Notes save after a short idle period
   - Matches a workspace feel without manual save friction

3. **Sidebar document navigation**
   - More scalable than horizontal tabs as document workspace features grow

4. **Dedicated bookmarks and global search pages**
   - Keeps saved knowledge and cross-workspace retrieval separate from discovery and RAG interfaces

## Testing report

Validated:

- `pytest tests/test_workspace.py -q`
- `pytest tests/test_workspace.py tests/test_projects.py tests/test_documents.py tests/test_discovery.py -q`
- `npm run build`

Results:

- backend regression subset: **13 passed**
- frontend build: **passed**

Verified coverage includes:

- notes create/update
- bookmarks persistence
- tags create/assign
- reading status updates
- project dashboard counts
- global search
- export endpoints

## Future scalability

Recommended next improvements:

1. Full markdown preview / split-view editor
2. Bookmark folders or collections
3. Saved global search queries
4. Activity filtering by type
5. Project-level export bundle including notes/bookmarks/metadata in one archive
6. Per-bookmark annotations and comments
7. Cross-note linking and backlinks

## Important constraint honored

This phase did **not** modify:

- OCR pipeline
- RAG logic
- embeddings
- vector search
- retrieval ranking
- LLM provider flow
