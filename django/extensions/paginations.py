from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import NotFound


class BasePagination(PageNumberPagination):
    invalid_page_message = '无效页面'

    def paginate_queryset(self, queryset, request, view=None):
        try:
            return super().paginate_queryset(queryset, request, view)
        except NotFound:
            params = request.query_params.copy()
            params[self.page_query_param] = 1
            request._request.GET = params
            request._request.META['QUERY_STRING'] = params.urlencode()
            return super().paginate_queryset(queryset, request, view)


class LimitedPagination(BasePagination):
    max_page_size = 16
    page_size = 16


class InfinitePagination(BasePagination):
    max_page_size = 999999
    page_size = 999999


__all__ = [
    'LimitedPagination', 'InfinitePagination',
]
