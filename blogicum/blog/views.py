from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now

from core.constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm, ProfileForm, RegistrationForm
from .models import Category, Comment, Post

User = get_user_model()


def filtered_select_posts(posts):
    return posts.select_related('author', 'category', 'location').annotate(
        comment_count=Count('comments')
    ).filter(
        is_published=True,
        pub_date__lte=now(),
        category__is_published=True,
    )


def paginate_queryset(request, queryset):
    return Paginator(queryset, 10).get_page(request.GET.get('page'))


def index(request):
    posts = filtered_select_posts(Post.objects.all())
    return render(request, 'blog/index.html', {'page_obj': paginate_queryset(request, posts)})


def post_detail(request, post_id):
    post = get_object_or_404(Post.objects.select_related('author', 'category', 'location'), pk=post_id)
    if (not post.is_published or post.pub_date > now() or not post.category.is_published) and request.user != post.author:
        from django.http import Http404
        raise Http404
    comments = post.comments.select_related('author').order_by('created_at')
    context = {'post': post, 'comments': comments, 'form': CommentForm()}
    return render(request, 'blog/detail.html', context)


def category_posts(request, category_slug):
    category = get_object_or_404(Category, slug=category_slug, is_published=True)
    posts = filtered_select_posts(category.posts.all())
    return render(request, 'blog/category.html', {
        'post_list': posts,
        'page_obj': paginate_queryset(request, posts),
        'category': category,
    })


@login_required
def create_post(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post.id)
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post.id)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post.id)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': PostForm(instance=post)})


def profile(request, username):
    profile_user = get_object_or_404(User, username=username)
    posts = Post.objects.filter(author=profile_user).select_related('author', 'category', 'location').annotate(
        comment_count=Count('comments')
    ).order_by('-pub_date')
    return render(request, 'blog/profile.html', {
        'profile': profile_user,
        'page_obj': paginate_queryset(request, posts),
    })


@login_required
def edit_profile(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/user.html', {'form': form})


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    form = CommentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
    return redirect('blog:post_detail', post_id=post.id)


@login_required
def edit_comment(request, post_id, comment_id):
    post = get_object_or_404(Post, pk=post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post=post)
    if comment.author != request.user:
        return redirect('blog:post_detail', post_id=post.id)
    form = CommentForm(request.POST or None, instance=comment)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post.id)
    return render(request, 'blog/comment.html', {'form': form, 'comment': comment})


@login_required
def delete_comment(request, post_id, comment_id):
    post = get_object_or_404(Post, pk=post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post=post)
    if comment.author != request.user:
        return redirect('blog:post_detail', post_id=post.id)
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post.id)
    return render(request, 'blog/comment.html', {'comment': comment, 'form': CommentForm(instance=comment)})


def registration(request):
    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('blog:profile', username=user.username)
    return render(request, 'registration/registration_form.html', {'form': form})
