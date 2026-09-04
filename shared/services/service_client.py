from typing import Any, Dict, Optional, Tuple

import httpx
from rest_framework import status
from rest_framework.exceptions import APIException


class ServiceClient:
    @staticmethod
    async def post(
        api_url: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Tuple[Any, int]:
        """Generic async POST request helper."""
        url = f"{api_url}{endpoint}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.post(
                    url, json=data, params=params, headers=headers
                )
                try:
                    parsed_data = response.json()
                except Exception:
                    parsed_data = (
                        {"detail": response.text}
                        if response.text
                        else {"detail": "No response body"}
                    )
                return parsed_data, response.status_code
            except httpx.RequestError as exc:
                raise APIException(
                    detail=f"Failed to reach service: {str(exc)}",
                    code=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

    @staticmethod
    async def get(
        api_url: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        follow_redirects: bool = False,
    ) -> Tuple[Any, int, httpx.Headers]:
        """Generic async GET helper returning (parsed_data, status_code, headers)."""
        url = f"{api_url}{endpoint}"

        async with httpx.AsyncClient(
            timeout=10.0, follow_redirects=follow_redirects
        ) as client:
            try:
                response = await client.get(url, params=params, headers=headers)
                try:
                    parsed_data = response.json() if response.content else {}
                except Exception:
                    parsed_data = {"detail": response.text} if response.text else {}

                return parsed_data, response.status_code, response.headers

            except httpx.RequestError as exc:
                raise APIException(
                    detail=f"Failed to reach service: {str(exc)}",
                    code=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

    @staticmethod
    async def put(
        api_url: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Tuple[Any, int]:
        """Generic async PUT request helper."""
        url = f"{api_url}{endpoint}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.put(
                    url, json=data, params=params, headers=headers
                )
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
        api_url: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Tuple[Any, int]:
        """Generic async PATCH request helper."""
        url = f"{api_url}{endpoint}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.patch(
                    url, json=data, params=params, headers=headers
                )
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
        api_url: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Tuple[Any, int]:
        """Generic async DELETE request helper."""
        url = f"{api_url}{endpoint}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.delete(url, params=params, headers=headers)
                return (
                    response.json() if response.content else {}
                ), response.status_code
            except httpx.RequestError as exc:
                raise APIException(
                    detail=f"Failed to reach service: {str(exc)}",
                    code=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
