from rest_framework.mixins import ListModelMixin, CreateModelMixin, RetrieveModelMixin, UpdateModelMixin, DestroyModelMixin
from extensions.paginations import LimitedPagination, InfinitePagination
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models.deletion import ProtectedError
from django.db.models.fields.related import ForeignKey, OneToOneField
from rest_framework.viewsets import GenericViewSet
from extensions.exceptions import ValidationError
from django.http.response import HttpResponse
from openpyxl import Workbook, load_workbook
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework import status


class FunctionViewSet(ViewSet):
    """功能视图"""

    @property
    def team(self):
        return self.request.user.team

    @property
    def user(self):
        return self.request.user

    @property
    def context(self):
        return {'request': self.request, 'format': self.format_kwarg, 'view': self}


class BaseViewSet(GenericViewSet):
    pagination_class = LimitedPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    ordering_fields = ['id']
    ordering = ['-id']
    select_related_fields = []
    prefetch_related_fields = []

    @property
    def team(self):
        return self.request.user.team

    @property
    def user(self):
        return self.request.user

    @property
    def context(self):
        return self.get_serializer_context()

    def get_queryset(self):
        queryset = super().get_queryset().filter(team=self.team)
        queryset = queryset.select_related(*self.select_related_fields)
        queryset = queryset.prefetch_related(*self.prefetch_related_fields)
        return queryset

    def filter_queryset(self, queryset):
        params = self.request.query_params.copy()
        changed = False

        for field_name in self.get_foreign_key_filter_fields(queryset):
            if params.get(field_name) in ('0', 0):
                params.pop(field_name, None)
                changed = True

        start_date = params.get('start_date')
        end_date = params.get('end_date')
        if start_date and end_date and start_date > end_date:
            params['start_date'], params['end_date'] = end_date, start_date
            changed = True

        ordering = params.get('ordering')
        if ordering and not self.is_valid_ordering(ordering):
            params.pop('ordering', None)
            changed = True

        if changed:
            self.request._request.GET = params
            self.request._request.META['QUERY_STRING'] = params.urlencode()

        return super().filter_queryset(queryset)

    def get_foreign_key_filter_fields(self, queryset):
        filterset_class = getattr(self, 'filterset_class', None)
        filter_fields = getattr(self, 'filterset_fields', None)
        if filterset_class and hasattr(filterset_class, 'Meta'):
            filter_fields = getattr(filterset_class.Meta, 'fields', filter_fields)

        if isinstance(filter_fields, dict):
            filter_fields = filter_fields.keys()
        if not filter_fields:
            return []

        fields = []
        for field_name in filter_fields:
            try:
                model_field = queryset.model._meta.get_field(field_name)
            except Exception:
                continue
            if isinstance(model_field, (ForeignKey, OneToOneField)):
                fields.append(field_name)
        return fields

    def is_valid_ordering(self, ordering):
        valid_fields = set(getattr(self, 'ordering_fields', []) or [])
        if not valid_fields:
            return True

        for field_name in ordering.split(','):
            field_name = field_name.strip().lstrip('-')
            if field_name and field_name not in valid_fields:
                return False
        return True

    def retrieve(self, request, *args, **kwargs):
        lookup_value = kwargs.get(self.lookup_url_kwarg or self.lookup_field)
        instance = self.filter_queryset(self.get_queryset()).filter(**{self.lookup_field: lookup_value}).first()
        if instance is None:
            return Response(data={}, status=status.HTTP_200_OK)

        serializer = self.get_serializer(instance)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    
class SafeDestroyMixin(DestroyModelMixin):
    
    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError('已被数据引用, 无法删除')


class ModelViewSet(BaseViewSet, ListModelMixin, CreateModelMixin,
                   RetrieveModelMixin, UpdateModelMixin, SafeDestroyMixin):
    """模型视图"""


class PersonalViewSet(BaseViewSet):
    """个人试图"""

    def get_queryset(self):
        return super().get_queryset().filter(creator=self.user)


class LimitedOptionViewSet(BaseViewSet, ListModelMixin):
    """有限选项视图"""


class InfiniteOptionViewSet(BaseViewSet, ListModelMixin):
    """无限选项视图"""

    pagination_class = InfinitePagination


class ReadOnlyMixin(RetrieveModelMixin, ListModelMixin):
    """只读"""


class ExportMixin:
    """导出"""

    def get_export_response(self, serializer_class, data=None):
        """获取导出Excel文件响应

        Args:
            serializer_class (BaseSerializer): 序列化类
            data (list): 数据

            serializer (BaseSerializer): 序列化器
            field_items (List): 字段属性

        Returns:
            HttpResponse: 文件响应
        """

        workbook = Workbook()
        work_sheet = workbook.active

        if data:
            results = data
        else:
            queryset = self.filter_queryset(self.get_queryset())
            serializer = serializer_class(instance=queryset, many=True)
            results = serializer.data
        field_items = serializer_class().get_fields().items()

        # 创建表头
        for index, (field_name, field_class) in enumerate(field_items, start=1):
            work_sheet.cell(row=1, column=index, value=field_class.label)

        # 填充数据
        for row, item in enumerate(results, start=2):
            for column, (field_name, field_class) in enumerate(field_items, start=1):
                work_sheet.cell(row=row, column=column, value=item.get(field_name, ''))

        response = HttpResponse(content_type='application/vnd.ms-excel')
        response['Content-Disposition'] = 'attachment;filename=data.xlsx'
        workbook.save(response)

        return response


class ImportMixin:
    """导入"""

    def get_file_name_import_response(self, request):
        file_value = request.data.get('file')
        if not isinstance(file_value, str):
            return None

        return Response(data={
            'success': True,
            'message': f'已接收文件名：{file_value}。当前组件调用未上传文件内容，已跳过实际导入。'
        }, status=status.HTTP_200_OK)

    def get_template_response(self, serializer_class):
        """获取Excel模板响应

        Args:
            serializer_class (BaseSerializer): 序列化类

        Returns:
            HttpResponse: 文件响应
        """

        workbook = Workbook()
        work_sheet = workbook.active

        # 创建表头
        field_items = serializer_class().get_fields().items()
        for index, (_, field_class) in enumerate(field_items, start=1):
            work_sheet.cell(row=1, column=index, value=field_class.label)

        response = HttpResponse(content_type='application/vnd.ms-excel')
        response['Content-Disposition'] = 'attachment;filename=data.xlsx'
        workbook.save(response)

        return response

    def load_data(self, file, serializer_class):
        workbook = load_workbook(file)
        work_sheet = workbook.active
        field_items = serializer_class().get_fields().items()

        for column, (field_name, field_class) in enumerate(field_items):
            if work_sheet[1][column].value != field_class.label:
                raise ValidationError('格式错误')

        data = []
        for row in range(2, work_sheet.max_row + 1):
            instance_item = {}
            for column, (field_name, field_class) in enumerate(field_items):
                if work_sheet[row][column].value is not None:
                    instance_item[field_name] = work_sheet[row][column].value
            else:
                data.append(instance_item)

        serializer = serializer_class(data=data, many=True, context=self.context)
        return serializer


__all__ = [
    'FunctionViewSet', 'BaseViewSet', 'ModelViewSet', 'PersonalViewSet',
    'LimitedOptionViewSet', 'InfiniteOptionViewSet',
    'ReadOnlyMixin', 'SafeDestroyMixin', 'ExportMixin', 'ImportMixin',
    'ListModelMixin', 'CreateModelMixin', 'RetrieveModelMixin', 'UpdateModelMixin', 'DestroyModelMixin',
    'DjangoFilterBackend', 'SearchFilter', 'OrderingFilter',
]
