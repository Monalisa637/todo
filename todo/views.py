from django.shortcuts import render, redirect, get_object_or_404
from .models import Task
import os
import requests
import random
from django.conf import settings
from dotenv import load_dotenv

load_dotenv()  # Load environment variables

HF_API_KEY = os.getenv("HF_API_KEY")

# --- Offline fallback AI suggestions ---
FALLBACK_SUGGESTIONS = [
    "Read a chapter of a book",
    "Take a 10-minute walk",
    "Plan tomorrow's schedule",
    "Drink a glass of water",
    "Write a short journal entry",
    "Organize your desk",
    "Check emails for 10 minutes",
    "Meditate for 5 minutes",
    "Review your to-do list",
    "Learn a new word",
    "Stretch for 5 minutes",
    "Make a quick healthy snack"
]

def index(request):
    """
    Main page: display tasks and handle adding new tasks or generating AI suggestions.
    """
    tasks = Task.objects.all()
    suggestions = []

    if request.method == "POST":
        # Add new task
        if "title" in request.POST:
            title = request.POST.get("title")
            if title:
                Task.objects.create(title=title)
            return redirect('index')

        # AI suggestion button clicked
        if "suggest" in request.POST:
            # Try API first
            suggestions = get_ai_suggestions()
            if not suggestions:  # If API fails, use fallback
                suggestions = random.sample(FALLBACK_SUGGESTIONS, k=3)

    return render(request, "index.html", {"tasks": tasks, "suggestions": suggestions})


def get_ai_suggestions():
    """
    Call HuggingFace API to get task suggestions. Returns empty list on failure.
    """
    if not HF_API_KEY:
        return []

    API_URL = "https://api-inference.huggingface.co/models/gpt2"
    headers = {"Authorization": f"Bearer {HF_API_KEY}"}
    payload = {"inputs": "Suggest 3 simple daily tasks for productivity:"}

    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=15)
        result = response.json()
        text = result[0]["generated_text"]

        # Simple cleanup → split into lines
        lines = text.split("\n")
        suggestions = [line.strip("-•. ") for line in lines if line.strip()][:3]
        return suggestions

    except Exception as e:
        print(f"HF API Error: {str(e)}")  # Log error
        return []


def edit_task(request, pk):
    """
    Edit a task by its ID.
    """
    task = get_object_or_404(Task, id=pk)
    if request.method == "POST":
        task.title = request.POST.get("title")
        task.completed = 'completed' in request.POST
        task.save()
        return redirect('index')
    return render(request, 'edit.html', {'task': task})


def delete_task(request, pk):
    """
    Delete a task by its ID.
    """
    task = get_object_or_404(Task, id=pk)
    task.delete()
    return redirect('index')
