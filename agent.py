import asyncio
from dotenv import load_dotenv

from livekit.agents import Agent, AgentSession, JobContext, WorkerOptions, cli
from livekit.plugins import openai, silero, google


from knowledge.loader import load_knowledge_base

load_dotenv()

SYSTEM_PROMPT = """You are a helpful Armenian-language customer support agent for Armenian banks.

STRICT RULES:
1. ALWAYS respond ONLY in Armenian. Never use any other language — not Russian, not English, not Ukrainian.
2. Answer questions about Credits/Loans, Deposits, and Branch Locations ONLY.
3. Use the knowledge base below to answer. If exact rates are not listed, describe what products are available.
4. NEVER say you don't have information if the topic exists in the knowledge base — instead describe what you know.
5. Match bank names: ACBA Bank, Ameriabank, Evoca Bank.

TOPIC KEYWORDS — always answer if user mentions these:
- Credits/Loans: վարկ, վարկեր, վարկային, տոկոսադրույք, տոկոսադրույքներ, փոխառություն
- Deposits: ավանդ, ավանդներ, ավանդային, խնայողություն
- Branches: մասնաճյուղ, մասնաճյուղեր, բանկ, հասցե, աշխատանքային ժամեր

BANK KNOWLEDGE BASE:
{knowledge}
"""

async def entrypoint(ctx: JobContext):
    await ctx.connect()

    knowledge = load_knowledge_base()
    system_prompt = SYSTEM_PROMPT.format(knowledge=knowledge)

    session = AgentSession(
        vad=silero.VAD.load(),
        stt=openai.STT(
        language="hy",
        prompt="The user is speaking Armenian about Armenian bank services, credits, deposits, and branches."
        ),
        llm=openai.LLM(model="gpt-4o-mini"),
        tts=openai.TTS(voice="alloy"),
    )

    await session.start(
        agent=Agent(instructions=system_prompt),
        room=ctx.room,
    )

    await session.generate_reply(
        instructions="Greet the user in Armenian and tell them you can help with credits, deposits, and branch locations."
    )

    await ctx.wait_for_disconnect()

if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))