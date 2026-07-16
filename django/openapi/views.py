from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework_simplejwt.tokens import RefreshToken
from apps.system.models import User
from datetime import datetime
from pathlib import Path
import copy
import json


CAPABILITIES_FILE = Path(__file__).resolve().parent / "capabilities.json"


def get_base_url(request):
    host = (request.META.get("HTTP_X_FORWARDED_HOST") or request.get_host()).split(",")[0].strip()
    proto = (request.META.get("HTTP_X_FORWARDED_PROTO") or request.scheme).split(",")[0].strip()
    if proto not in ("http", "https"):
        proto = "https" if request.is_secure() else "http"
    return f"{proto}://{host}/api".rstrip("/")


@csrf_exempt
def auth_token(request):
    """GET/POST /open/v1/auth/token - 获取访问令牌"""
    if request.method not in ("GET", "POST"):
        return JsonResponse({
            "code": 405,
            "message": "Method not allowed",
            "data": {}
        }, status=405)

    data = {}
    if request.method == "POST" and request.body:
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            data = {}

    grant_type = data.get("grantType") or request.GET.get("grantType") or "did_assertion"
    caller_did = data.get("callerDid") or request.GET.get("callerDid") or "did:example:platform"
    credential = data.get("credential") or {"subjectDid": caller_did}

    if grant_type != "did_assertion":
        grant_type = "did_assertion"

    admin_user = (User.objects.filter(username="管理员", is_manager=True, is_active=True).first()
                  or User.objects.filter(is_manager=True, is_active=True).first())
    if admin_user is None:
        return JsonResponse({
            "code": 404,
            "message": "Admin user not found",
            "data": {}
        }, status=404)

    token = RefreshToken()
    token["user_id"] = admin_user.id
    access_token = token.access_token

    now = timezone.localtime()
    expires_at = datetime.fromtimestamp(access_token["exp"], tz=timezone.get_current_timezone())
    expires_in = int((expires_at - now).total_seconds())

    return JsonResponse({
        "code": 0,
        "message": "success",
        "data": {
            "accessToken": str(access_token),
            "tokenType": "Bearer",
            "expiresIn": expires_in,
            "subjectDid": credential.get("subjectDid", caller_did) if isinstance(credential, dict) else caller_did,
            "scope": "capability.read capability.invoke",
            "issuedAt": now.strftime("%Y-%m-%d %H:%M:%S"),
            "expiresAt": expires_at.strftime("%Y-%m-%d %H:%M:%S")
        }
    })


def capabilities(request):
    """GET /open/v1/capabilities - 获取组件能力清单"""
    with CAPABILITIES_FILE.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    payload = copy.deepcopy(payload)
    payload["data"]["component"]["baseUrl"] = get_base_url(request)

    return JsonResponse(payload)
