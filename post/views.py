from .models import Post, PostComment, PostLike, CommentLike
from .serializers import PostSerializer, CommentSerializer, PostLikeSerializer, CommentLikeSerializer
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAuthenticatedOrReadOnly
from shared.custom_pagination import CustomPagination
from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404



class PostListApiView(generics.ListAPIView):
    serializer_class = PostSerializer
    permission_classes = [AllowAny]
    pagination_class = CustomPagination

    def get_queryset(self):
        return Post.objects.all()

class PostCreateView(generics.CreateAPIView):
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated, ]

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)
    
class PostRetrieveUpdateDestroyView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Post.objects.all()
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, ]
    
    def put(self, request, *args, **kwargs):
        post = self.get_object()
        serializer = self.serializer_class(post, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, *args, **kwargs):
        post = self.get_object()
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    

class PostCommentListView(generics.ListAPIView):
    serializer_class = CommentSerializer
    permission_class = [AllowAny, ]

    def get_queryset(self):
        post_id = self.kwargs['pk']
        queryset = PostComment.objects.filter(post__id=post_id)
        return queryset

class PostCommentCreateView(generics.CreateAPIView):
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated, ]

    def perform_create(self, serializer):
        post_id = self.kwargs['pk']
        serializer.save(author=self.request.user, post_id=post_id)

    
class CommentListCreateApiView(generics.ListCreateAPIView):
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, ]
    queryset = PostComment.objects.all()
    pagination_class = CustomPagination

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

class CommentRetrieveView(generics.RetrieveAPIView):
    serializer_class = CommentLikeSerializer
    permission_classes = [AllowAny,]
    queryset = PostComment.objects.all()

class PostLikeListView(generics.ListAPIView):
    serializer_class = PostLikeSerializer
    permission_classes = [AllowAny, ]

    def get_queryset(self):
        post_id = self.kwargs['pk']
        return PostLike.objects.filter(post_id=post_id)

class CommentLikeListView(generics.ListCreateAPIView):
    serializer_class = CommentLikeSerializer
    permission_classes = [AllowAny, ]

    def get_queryset(self):
        comment_id = self.kwargs['pk']
        return CommentLike.objects.filter(comment_id=comment_id)

class PostLikeApiView(APIView):
    
    def post(self, request,pk):
        try: 
            post_like = PostLike.objects.create(
                author = self.request.user,
                post_id = pk
            )
            serializer = PostLikeSerializer(post_like)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            post_like = PostLike.objects.get(post_id=pk, author=request.user)
            post_like.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_404_NOT_FOUND)

class CommentLikeApiView(APIView):
    
    def post(self, request, pk):
        comment = get_object_or_404(PostComment, id=pk)
        comment_like, created = CommentLike.objects.get_or_create(
            author=request.user,
            comment=comment
        )
        
        if not created:
            return Response({'detail': 'Siz allaqachon layk bosgansiz.'}, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = CommentLikeSerializer(comment_like)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def delete(self, request, pk):

        try:
            comment_like = CommentLike.objects.get(comment_id=pk, author=request.user)
            comment_like.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except CommentLike.DoesNotExist:
            return Response({'error': 'Layk topilmadi.'}, status=status.HTTP_404_NOT_FOUND)