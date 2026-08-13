import inspect

from asgiref.sync import sync_to_async
from rest_framework.views import APIView


class AsyncAPIView(APIView):
    """
    APIView supporting both synchronous and asynchronous
    HTTP method handlers.
    """

    async def dispatch(self, request, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs

        try:
            # initialize_request is part of DRF's sync lifecycle
            request = await sync_to_async(
                self.initialize_request,
                thread_sensitive=True,
            )(request, *args, **kwargs)

            self.request = request
            self.headers = self.default_response_headers

            # Authentication, permissions, throttling, etc.
            await sync_to_async(
                self.initial,
                thread_sensitive=True,
            )(request, *args, **kwargs)

            if request.method.lower() in self.http_method_names:
                handler = getattr(
                    self,
                    request.method.lower(),
                    self.http_method_not_allowed,
                )
            else:
                handler = self.http_method_not_allowed

            if inspect.iscoroutinefunction(handler):
                response = await handler(request, *args, **kwargs)
            else:
                response = await sync_to_async(
                    handler,
                    thread_sensitive=True,
                )(request, *args, **kwargs)

        except Exception as exc:
            response = await sync_to_async(
                self.handle_exception,
                thread_sensitive=True,
            )(exc)

        response = await sync_to_async(
            self.finalize_response,
            thread_sensitive=True,
        )(request, response, *args, **kwargs)

        self.response = response
        return response