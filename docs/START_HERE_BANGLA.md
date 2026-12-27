# আরিফ ভাই — Local setup (বাংলা)

1. ZIP Extract করো। Anaconda Prompt-এ README.md থাকা folder-এ যাও।
2. `conda create -n arifgpt-ai python=3.11 -y`
3. `conda activate arifgpt-ai`
4. `python -m pip install -r requirements.txt`
5. `python scripts/setup_env.py` — Colab-এ ব্যবহৃত Groq API key hidden input-এ paste করো। আলাদা API service key নিজে generate হবে।
6. `python -m app` — terminal চালু রাখো। Browser-এ http://127.0.0.1:8000/health দেখো।
7. দ্বিতীয় Anaconda Prompt খুলে একই folder-এ যাও, env activate করো। `python -m streamlit run frontend/app.py --server.address=127.0.0.1`।
8. http://localhost:8501-এ chat করো। Sidebar-এ workspace token নিরাপদে save করলে পরে restore করতে পারবে। এটি password-এর মতো private।
9. `python -m unittest discover -s tests -v` — offline tests। চাইলে running API দিয়ে `python scripts/smoke_test.py --live`।
10. GitHub push → Render API deploy → Streamlit deploy (docs/DEPLOYMENT.md)।

API key বা workspace token screenshot, GitHub বা chat-এ share করবে না।
তোমার laptop-এ GPU বা local model weights লাগবে না। Internet এবং Groq quota লাগবে।
