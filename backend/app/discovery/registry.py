import logging
from typing import Type

from app.discovery.base import DiscoveryProvider
from app.discovery.providers.arxiv import ArxivProvider
from app.discovery.providers.core import CoreProvider
from app.discovery.providers.crossref import CrossrefProvider
from app.discovery.providers.github import GitHubProvider
from app.discovery.providers.government import GovernmentProvider
from app.discovery.providers.huggingface import HuggingFaceProvider
from app.discovery.providers.news import NewsProvider
from app.discovery.providers.pubmed import PubMedProvider
from app.discovery.providers.semantic_scholar import SemanticScholarProvider

logger = logging.getLogger(__name__)

_PROVIDER_CLASSES: list[Type] = [
    ArxivProvider,
    SemanticScholarProvider,
    CrossrefProvider,
    PubMedProvider,
    CoreProvider,
    GitHubProvider,
    HuggingFaceProvider,
    GovernmentProvider,
    NewsProvider,
]


def get_provider_registry() -> dict[str, DiscoveryProvider]:
    """Instantiate all registered providers; keyed by provider_id."""
    registry: dict[str, DiscoveryProvider] = {}
    for provider_cls in _PROVIDER_CLASSES:
        provider = provider_cls()
        if provider.enabled:
            registry[provider.provider_id] = provider
    return registry


def list_available_providers() -> list[dict[str, str]]:
    return [
        {"id": p.provider_id, "name": p.display_name}
        for p in get_provider_registry().values()
    ]
