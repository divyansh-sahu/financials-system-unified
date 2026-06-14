"""Shared dependencies — single EdgarService instance for all routes."""

from edgar import EdgarService

service = EdgarService()
