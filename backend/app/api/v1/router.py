from fastapi import APIRouter

from app.api.v1.endpoints import (
    agent,
    analytics,
    auth,
    chat,
    debug,
    discovery,
    documents,
    intelligence,
    llm,
    projects,
    reports,
    retrieval,
    traces,
    workspace,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(analytics.router)
api_router.include_router(documents.router)
api_router.include_router(retrieval.router)
api_router.include_router(chat.router)
api_router.include_router(intelligence.router)
api_router.include_router(discovery.router)
api_router.include_router(workspace.router)
api_router.include_router(reports.router)
api_router.include_router(agent.router)
api_router.include_router(llm.router)
api_router.include_router(traces.router)
api_router.include_router(debug.router)
