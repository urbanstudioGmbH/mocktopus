import OpenAI from "openai";

const client = new OpenAI({
  baseURL: "http://127.0.0.1:8000/v1",
  apiKey: "mocktopus",
});

const completion = await client.chat.completions.create({
  model: "mocktopus/echo",
  messages: [{role: "user", content: "Hello from JavaScript."}],
});
console.log(completion.choices[0].message.content);
