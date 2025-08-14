from __future__ import annotations

from .prisma_client import prisma


async def seed_static() -> None:
    # Teams
    await prisma.teams.upsert(
        where={"name": "General"},
        data={
            "create": {"name": "General"},
            "update": {},
        },
    )
    # Domains
    for key, name in [("general", "General"), ("engineering", "Engineering"), ("marketing", "Marketing")]:
        await prisma.domains.upsert(
            where={"key": key},
            data={
                "create": {"key": key, "name": name},
                "update": {},
            },
        )
    # Tags
    for key, name in [("prompting", "Prompting"), ("analysis", "Analysis"), ("email", "Email")]:
        await prisma.tags.upsert(
            where={"key": key},
            data={
                "create": {"key": key, "name": name},
                "update": {},
            },
        )


