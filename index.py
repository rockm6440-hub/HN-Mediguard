from app import create_app

# Vercel's supported Python entrypoint. Keep the Flask app factory in app/.
app = create_app()
