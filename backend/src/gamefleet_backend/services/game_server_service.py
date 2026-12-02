from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from gamefleet_backend.db.models.game_server import GameServer
from gamefleet_backend.models.game_server_type import GameServerType


class GameServerService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_all_servers(self) -> Sequence[GameServer]:
        return (await self.session.scalars(select(GameServer))).all()

    async def get_server_by_id(self, server_id: str) -> GameServer | None:
        return await self.session.get(GameServer, server_id)

    async def get_servers_by_type(self, server_type: GameServerType) -> Sequence[GameServer]:
        return (await self.session.scalars(select(GameServer).where(GameServer.game == server_type))).all()

    async def create_server(self, server_data: dict) -> GameServer:
        server = GameServer(**server_data)
        self.session.add(server)
        await self.session.commit()
        await self.session.refresh(server)
        return server

    async def update_server(self, server_id: str, server_data: dict) -> GameServer | None:
        """Set the given fields. None when the server does not exist."""
        if server := await self.get_server_by_id(server_id):
            for key, value in server_data.items():
                if hasattr(server, key):
                    setattr(server, key, value)
            await self.session.commit()
            await self.session.refresh(server)
        return server

    async def delete_server(self, server_id: str) -> bool:
        if server := await self.get_server_by_id(server_id):
            await self.session.delete(server)
            await self.session.commit()
            return True
        return False
