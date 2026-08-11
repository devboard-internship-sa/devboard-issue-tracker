import httpx
from rest_framework import status
from rest_framework.exceptions import APIException


class ServiceClient:
    @staticmethod
    async def post(
        api_url: str, endpoint: str, data: dict, headers: dict = None
    ) -> tuple[dict, int]:
        """Generic async POST request helper."""
        url = f"{api_url}{endpoint}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.post(url, json=data, headers=headers)
                return (
                    response.json() if response.content else {}
                ), response.status_code
            except httpx.RequestError as exc:
                raise APIException(
                    detail=f"Failed to reach service: {str(exc)}",
                    code=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

    @staticmethod
    async def get(
        api_url: str, endpoint: str, headers: dict = None
    ) -> tuple[dict, int]:
        """Generic async GET request helper."""
        url = f"{api_url}{endpoint}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.get(url, headers=headers)
                return (
                    response.json() if response.content else {}
                ), response.status_code
            except httpx.RequestError as exc:
                raise APIException(
                    detail=f"Failed to reach service: {str(exc)}",
                    code=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

    @staticmethod
    async def put(
        api_url: str, endpoint: str, data: dict = None, headers: dict = None
    ) -> tuple[dict, int]:
        """Generic async PUT request helper."""
        url = f"{api_url}{endpoint}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.put(url, json=data, headers=headers)
                return (
                    response.json() if response.content else {}
                ), response.status_code
            except httpx.RequestError as exc:
                raise APIException(
                    detail=f"Failed to reach service: {str(exc)}",
                    code=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

    @staticmethod
    async def patch(
        api_url: str, endpoint: str, data: dict = None, headers: dict = None
    ) -> tuple[dict, int]:
        """Generic async PATCH request helper."""
        url = f"{api_url}{endpoint}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.patch(url, json=data, headers=headers)
                return (
                    response.json() if response.content else {}
                ), response.status_code
            except httpx.RequestError as exc:
                raise APIException(
                    detail=f"Failed to reach service: {str(exc)}",
                    code=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

    @staticmethod
    async def delete(
        api_url: str, endpoint: str, headers: dict = None
    ) -> tuple[dict, int]:
        """Generic async DELETE request helper."""
        url = f"{api_url}{endpoint}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.delete(url, headers=headers)
                return (
                    response.json() if response.content else {}
                ), response.status_code
            except httpx.RequestError as exc:
                raise APIException(
                    detail=f"Failed to reach service: {str(exc)}",
                    code=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
