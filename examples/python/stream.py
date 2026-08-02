from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="mocktopus")
stream = client.chat.completions.create(
    model="mocktopus/echo",
    messages=[{"role": "user", "content": "Release the chunks."}],
    stream=True,
)
for chunk in stream:
    print(chunk.choices[0].delta.content or "", end="", flush=True)
print()
