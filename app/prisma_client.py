from __future__ import annotations

import os
from prisma import Prisma

prisma = Prisma()

async def connect():
    await prisma.connect()

async def disconnect():
    await prisma.disconnect()


