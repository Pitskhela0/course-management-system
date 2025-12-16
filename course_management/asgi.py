# course_management/asgi.py
import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
import apps.courses.routing

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "course_management.settings")

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(
        URLRouter(
            apps.courses.routing.websocket_urlpatterns
        )
    ),
})

print("ASGI WITH CHANNELS LOADED")
