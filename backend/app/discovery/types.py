from enum import Enum


class DiscoveryDocumentType(str, Enum):
    research_paper = "research_paper"
    news = "news"
    technical_documentation = "technical_documentation"
    government_report = "government_report"
    dataset = "dataset"
    other = "other"


class DiscoverySourceType(str, Enum):
    arxiv = "arxiv"
    semantic_scholar = "semantic_scholar"
    crossref = "crossref"
    pubmed = "pubmed"
    core = "core"
    github = "github"
    huggingface = "huggingface"
    news = "news"
    government = "government"
    dataset = "dataset"
