from rest_framework.pagination import PageNumberPagination


class StandardPageNumberPagination(PageNumberPagination):
    """允许客户端在受控范围内选择页大小。"""

    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 200
