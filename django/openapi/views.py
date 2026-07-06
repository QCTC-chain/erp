from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework_simplejwt.tokens import RefreshToken
from apps.system.models import User
import json
from datetime import datetime


@csrf_exempt
def auth_token(request):
    """POST /open/v1/auth/token - 获取访问令牌"""
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            grant_type = data.get("grantType")
            caller_did = data.get("callerDid")
            credential = data.get("credential")
            
            # 验证必填参数
            if not all([grant_type, caller_did, credential]):
                return JsonResponse({
                    "code": 400,
                    "message": "Missing required parameters",
                    "data": {}
                }, status=400)
            
            # 验证 grantType
            if grant_type != "did_assertion":
                return JsonResponse({
                    "code": 400,
                    "message": "Invalid grantType",
                    "data": {}
                }, status=400)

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
                    "subjectDid": caller_did,
                    "scope": "capability.read capability.invoke",
                    "issuedAt": now.strftime("%Y-%m-%d %H:%M:%S"),
                    "expiresAt": expires_at.strftime("%Y-%m-%d %H:%M:%S")
                }
            })
            
        except json.JSONDecodeError:
            return JsonResponse({
                "code": 400,
                "message": "Invalid JSON",
                "data": {}
            }, status=400)
    
    return JsonResponse({
        "code": 405,
        "message": "Method not allowed",
        "data": {}
    }, status=405)


def capabilities(request):
    """GET /open/v1/capabilities - 获取组件能力清单"""
    return JsonResponse({
        "code": 0,
        "message": "success",
        "data": {
            "component": {
                "componentCode": "erp_custom_component",
                "componentName": "ERP自定义组件",
                "componentType": "custom",
                "deployDomain": "CLOUD",
                "provider": "ERP团队",
                "version": "1.0.0",
                "protocolVersion": "1.0",
                "baseUrl": "http://localhost:8001",
                "authPath": "/open/v1/auth/token",
                "capabilityPath": "/open/v1/capabilities"
            },
            "capabilities": []
        }
    })
