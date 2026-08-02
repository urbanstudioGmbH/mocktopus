from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="mocktopus")
completion = client.chat.completions.create(
    model="mocktopus/eliza",
    messages=[{"role": "user", "content": "My tests are nervous."}],
)
print(completion.choices[0].message.content)
