
from langchain.agents import create_agent
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from dotenv import load_dotenv
from tools import web_search, scrape_url

import os


load_dotenv()

if not os.getenv("GROQ_API_KEY"):
    raise ValueError("GROQ_API_KEY is missing from .env")


llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0,
    max_tokens=4096,
    max_retries=2
)


#1st agent 
def build_search_agent():
    return create_agent(
        model = llm,
        tools= [web_search]
    )

#2nd agent 

def build_reader_agent():
    return create_agent(
        model = llm,
        tools = [scrape_url]
    )


#writer chain 


writer_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are an expert research analyst and academic writer.

        Produce complete, detailed, factual research reports.
        Never stop midway through a sentence or section.
        Do not invent facts, statistics, studies or citations.
        Clearly distinguish verified evidence from general analysis.
        """
    ),
    (
        "human",
        """Write a comprehensive research report.

Topic: {topic}

Research Gathered:
{research}

Use this structure:

1. Introduction
2. Research Methodology
3. Key Findings
   - Explain at least 4 major findings.
   - Include supporting evidence.
   - Discuss practical implications.
4. Risk Mitigation Strategies
5. Conclusion
6. References
   - Include source titles and URLs.

IMPORTANT:
- Complete every section.
- Do not fabricate quantitative evidence.
- Use only information supported by the research.
- Ensure the conclusion is complete.
- Write professionally.
"""
    ),
])

writer_chain = writer_prompt | llm | StrOutputParser()

writer_chain = writer_prompt | llm | StrOutputParser()

#critic_chain 

critic_prompt = ChatPromptTemplate.from_messages([
     ("system", "You are a sharp and constructive research critic. Be honest and specific."),
    ("human", """Review the research report below and evaluate it strictly.

Report:
{report}

Respond in this exact format:

Score: X/10

Strengths:
- ...
- ...

Areas to Improve:
- ...
- ...

One line verdict:
..."""),
])

critic_chain = critic_prompt | llm | StrOutputParser()