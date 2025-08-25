from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema

from ..serializers.file import FileUploadSerializer


@extend_schema(
    request={
        'type': 'object',
        'properties': {
            'file': {'type': 'string', 'format': 'binary'},
            'original_name': {'type': 'string'}
        },
        'required': ['file']
    },
    responses={201: FileUploadSerializer},
    description="Upload a file for homework submissions"
)
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def upload_file(request):
    serializer = FileUploadSerializer(data=request.data, context={'request': request})

    if serializer.is_valid():
        file_obj = serializer.save()
        return Response(
            FileUploadSerializer(file_obj).data,
            status=status.HTTP_201_CREATED
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)