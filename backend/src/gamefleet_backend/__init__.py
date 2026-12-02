from dotenv import load_dotenv

# Native runs find the repository's .env by walking up from here. Containers get none. Real environment variables
# take precedence.
load_dotenv()
