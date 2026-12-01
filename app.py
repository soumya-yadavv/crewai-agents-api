"""
CrewAI Agents API - standalone submission file.

The ten original project implementations are embedded below so this repository
can contain only app.py, requirements.txt, and README.md.
"""

import json
import os
import sys
import types
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

APP_DIR = Path(__file__).resolve().parent

# Load the local project key for development. On a hosting platform, configure
# GOOGLE_API_KEY as an environment variable instead of uploading a .env file.
load_dotenv(APP_DIR.parent / ".env")
api_key = (
    os.getenv("GOOGLE_API_KEY")
    or os.getenv("GEMINI_API_KEY")
    or os.getenv("GEMINI_API_KEY1")
)
if not api_key:
    raise RuntimeError(
        "Gemini API key is missing. Set GOOGLE_API_KEY in the hosting "
        "platform's environment variables, or use the parent project's "
        ".env file for local development."
    )

# Each project expects one or more of these variable names.
os.environ["GOOGLE_API_KEY"] = api_key
os.environ["GEMINI_API_KEY"] = api_key
os.environ["GEMINI_API_KEY1"] = api_key

# Some projects write files relative to the current working directory.
(Path.cwd() / "reports").mkdir(parents=True, exist_ok=True)
(APP_DIR / "reports").mkdir(parents=True, exist_ok=True)
(APP_DIR / "projects").mkdir(parents=True, exist_ok=True)

# Original project source code. Each source is executed in its own module
# namespace to prevent names such as "llm", "ROOT_DIR", and "REPORTS_DIR"
# from overwriting one another.
PROJECT_SOURCES = {
    1: r'''import os
from crewai import Agent, Task, Crew, Process, LLM
from ddgs import DDGS


def run_blog_post(topic: str):

    # 1. Configure Gemini
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is not configured.")

    llm = LLM(
        model="gemini/gemini-3.1-flash-lite-preview",
        api_key=api_key,
        temperature=0.4
    )

    # 2. Search the web
    def search_web(topic):
        results = DDGS().text(topic, max_results=5)
        research = []

        for item in results:
            research.append(
                f"Title: {item.get('title', '')}\n"
                f"Description: {item.get('body', '')}\n"
                f"URL: {item.get('href', '')}"
            )

        return "\n\n".join(research)

    try:
        research_data = search_web(topic)
    except Exception as e:
        print("Search failed:", e)
        research_data = (
            "No web search results available. "
            "Avoid unsupported factual claims."
        )

    # 3. Create agents
    researcher = Agent(
        role="Researcher",
        goal="Analyze search results and identify useful facts",
        backstory="You are a careful web researcher.",
        llm=llm,
        verbose=True
    )

    writer = Agent(
        role="Blog Writer",
        goal="Write an engaging blog post of approximately 600 words",
        backstory="You write clear, informative blog posts.",
        llm=llm,
        verbose=True
    )

    editor = Agent(
        role="Editor",
        goal="Polish the blog post and check factual consistency",
        backstory="You are an experienced editor.",
        llm=llm,
        verbose=True
    )

    # 4. Create tasks
    research_task = Task(
        description=f"""
        Research topic: {topic}

        Analyze these DDGS search results:
        {research_data}

        Identify key facts, benefits, challenges and examples.
        Keep source URLs and do not invent facts.
        """,
        expected_output="Research notes with facts and source URLs.",
        agent=researcher
    )

    writing_task = Task(
        description=f"""
        Write a blog post about {topic} using the research.

        Include a title, introduction, headings, examples,
        benefits, challenges and conclusion.

        Write approximately 600 words in Markdown.
        Preserve relevant source URLs.
        """,
        expected_output="A complete Markdown blog post.",
        agent=writer,
        context=[research_task]
    )

    editing_task = Task(
        description="""
        Edit the blog post for grammar, clarity, structure
        and factual consistency.

        Preserve useful source URLs.
        Return only the final polished blog post in Markdown.
        """,
        expected_output="A polished final blog post in Markdown.",
        agent=editor,
        context=[research_task, writing_task]
    )

    # 5. Create Crew
    blog_crew = Crew(
        agents=[researcher, writer, editor],
        tasks=[research_task, writing_task, editing_task],
        process=Process.sequential,
        verbose=True
    )

    # 6. Run Crew
    result = blog_crew.kickoff()

    # 7. Return output to FastAPI
    return str(result)


def agent1(data: dict):
    topic = data.get("input")

    if not topic:
        return {"error": "Please provide a blog topic"}

    result = run_blog_post(topic)

    return {"output": result}
''',
    2: r'''
import os
import re
import urllib.request
from datetime import datetime
from html.parser import HTMLParser
from urllib.parse import urlparse

from crewai import Agent, Task, Crew, Process, LLM
from ddgs import DDGS


# 1. Extract readable text from websites
class TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ["script", "style", "noscript", "svg"]:
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ["script", "style", "noscript", "svg"] and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            text = data.strip()
            if text:
                self.text.append(text)


# 2. Scrape a competitor website
def scrape_website(url):
    try:
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urllib.request.urlopen(request, timeout=15) as response:
            content_type = response.headers.get("Content-Type", "")

            if "text/html" not in content_type:
                return "The website did not return an HTML page."

            html = response.read(1_000_000).decode(
                "utf-8", errors="ignore"
            )

        parser = TextParser()
        parser.feed(html)

        return " ".join(parser.text)[:6000]

    except Exception as e:
        return f"Website scraping failed: {e}"


# 3. Search for competitor information using DDGS
def search_competitor(url):
    domain = urlparse(url).netloc.replace("www.", "")
    search_results = []

    queries = [
        f"site:{domain} pricing plans",
        f"site:{domain} products services features",
        f"{domain} latest news announcements"
    ]

    try:
        with DDGS() as ddgs:
            for query in queries:
                results = ddgs.text(query, max_results=3)

                for item in results:
                    search_results.append(
                        f"Title: {item.get('title', '')}\n"
                        f"Description: {item.get('body', '')}\n"
                        f"URL: {item.get('href', '')}"
                    )

    except Exception as e:
        search_results.append(f"DDGS search failed: {e}")

    return "\n\n".join(search_results)


# 4. Normalize and validate competitor URLs
def normalize_url(url):
    url = url.strip()

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Invalid competitor URL: {url}")

    return url


# 5. Main function called by FastAPI
def run_competitor_analysis(competitors: list[str]):

    # Read Gemini API key from environment
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is missing. Check your root .env file."
        )

    if len(competitors) != 3:
        raise ValueError("Please provide exactly 3 competitor URLs.")

    competitors = [normalize_url(url) for url in competitors]

    # Configure Gemini
    llm = LLM(
        model="gemini/gemini-3.1-flash-lite-preview",
        api_key=api_key,
        temperature=0.3
    )

    # 6. Research each competitor
    research_data = {}

    for url in competitors:
        domain = urlparse(url).netloc

        print(f"\nResearching {domain}...")

        website_text = scrape_website(url)
        search_text = search_competitor(url)

        research_data[url] = f"""
        WEBSITE: {url}

        WEBSITE CONTENT:
        {website_text}

        SEARCH RESULTS:
        {search_text}
        """

    # 7. Create specialist agents
    site_scraper = Agent(
        role="Site Scraper",
        goal="Analyze competitor website content and identify products and features",
        backstory="You extract useful business information from website content.",
        llm=llm,
        verbose=True
    )

    pricing_analyst = Agent(
        role="Pricing Analyst",
        goal="Compare competitor pricing, plans and value propositions",
        backstory="You specialize in competitive pricing research.",
        llm=llm,
        verbose=True
    )

    news_analyst = Agent(
        role="News Analyst",
        goal="Identify competitor announcements and recent developments",
        backstory="You analyze public news and market developments.",
        llm=llm,
        verbose=True
    )

    strategist = Agent(
        role="Business Strategist",
        goal="Prepare an evidence-based competitor SWOT analysis",
        backstory="You turn competitive research into actionable insights.",
        llm=llm,
        verbose=True
    )

    # 8. Create manager agent
    manager = Agent(
        role="Research Manager",
        goal="Coordinate the specialist agents and deliver a complete report",
        backstory="You manage competitive research and ensure findings are consistent.",
        llm=llm,
        allow_delegation=True,
        verbose=True
    )

    # 9. Create specialist tasks
    site_task = Task(
        description=f"""
        Analyze the following website research for all competitors.

        {research_data}

        Identify each competitor's:
        - Main products and services
        - Target customers
        - Key features
        - Differentiators

        Use only the supplied evidence and include source URLs.
        Mark missing information as unavailable.
        """,
        expected_output="Competitor website and product comparison.",
        agent=site_scraper
    )

    pricing_task = Task(
        description=f"""
        Compare pricing and plans for these competitors.

        {research_data}

        Identify published prices, plan names, included features
        and differences in value.

        Never invent prices. Clearly state when pricing is unavailable.
        Include source URLs.
        """,
        expected_output="A pricing comparison with evidence and source URLs.",
        agent=pricing_analyst
    )

    news_task = Task(
        description=f"""
        Analyze public announcements and news for these competitors.

        {research_data}

        Summarize relevant developments, partnerships, launches
        and market activity.

        Distinguish dated news from undated search results.
        Do not describe a result as recent without date evidence.
        Include source URLs.
        """,
        expected_output="A competitor news summary with sources and dates.",
        agent=news_analyst
    )

    strategy_task = Task(
        description=f"""
        Create a competitor analysis report for:

        {competitors}

        Use the outputs of the website, pricing and news analysis tasks.

        Include:
        1. Executive summary
        2. Competitor comparison table
        3. Product and feature comparison
        4. Pricing comparison
        5. Market and news insights
        6. SWOT analysis for each competitor
        7. Opportunities and recommendations
        8. Source URLs and research limitations

        Do not invent evidence, pricing or market-share figures.
        Separate verified observations from strategic inferences.
        Write the report in Markdown.
        """,
        expected_output="A complete evidence-based competitor report in Markdown.",
        agent=strategist,
        context=[site_task, pricing_task, news_task]
    )

    # 10. Create and run hierarchical Crew
    competitor_crew = Crew(
        agents=[
            site_scraper,
            pricing_analyst,
            news_analyst,
            strategist
        ],
        tasks=[
            site_task,
            pricing_task,
            news_task,
            strategy_task
        ],
        process=Process.hierarchical,
        manager_agent=manager,
        verbose=True
    )

    # Synchronous execution for FastAPI
    result = competitor_crew.kickoff()

    # 11. Save report locally
    os.makedirs("reports", exist_ok=True)

    filename = (
        "competitor_report_"
        + datetime.now().strftime("%Y%m%d_%H%M%S")
        + ".md"
    )

    report_path = os.path.join("reports", filename)

    with open(report_path, "w", encoding="utf-8") as file:
        file.write(str(result))

    print("\nCompetitor analysis completed!")
    print(f"Report saved at: {report_path}")

    return str(result)
''',
    3: r'''
import os

from crewai import Agent, Task, Crew, Process, LLM


def run_meeting_notes(transcript: str):

    # 1. Get Gemini API key from local environment
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing in .env")

    # 2. Configure Gemini
    llm = LLM(
        model="gemini/gemini-3.1-flash-lite-preview",
        api_key=api_key
    )

    # 3. Validate transcript
    if not transcript or not transcript.strip():
        raise ValueError("Please provide a meeting transcript.")

    # 4. Save transcript locally
    os.makedirs("reports", exist_ok=True)

    with open("reports/transcript.txt", "w", encoding="utf-8") as file:
        file.write(transcript)

    # 5. Create Summarizer agent
    summarizer = Agent(
        role="Meeting Summarizer",
        goal="Create a clear summary of the meeting in exactly 5 lines.",
        backstory="You summarize meeting discussions accurately.",
        llm=llm,
        verbose=True
    )

    # 6. Create Action Finder agent
    action_finder = Agent(
        role="Action Item Finder",
        goal="Identify action items, their owners, and due dates.",
        backstory="You carefully extract tasks and deadlines from meetings.",
        llm=llm,
        verbose=True
    )

    # 7. Create Decision Logger agent
    decision_logger = Agent(
        role="Decision Logger",
        goal="List the important decisions made during the meeting.",
        backstory="You maintain accurate records of team decisions.",
        llm=llm,
        verbose=True
    )

    # 8. Create summary task
    summary_task = Task(
        description=(
            "Read this meeting transcript and write a summary in exactly "
            "5 lines:\n\n" + transcript
        ),
        expected_output="A meeting summary containing exactly 5 lines.",
        agent=summarizer,
        async_execution=True
    )

    # 9. Create action item task
    action_task = Task(
        description=(
            "Find every action item. Include the task, responsible person, "
            "and due date. Write 'Not specified' if a detail is missing.\n\n"
            + transcript
        ),
        expected_output="A list of action items, owners, and due dates.",
        agent=action_finder,
        async_execution=True
    )

    # 10. Create decision task
    decision_task = Task(
        description=(
            "Extract the decisions explicitly made in this meeting. "
            "Do not invent decisions.\n\n" + transcript
        ),
        expected_output="A list of confirmed meeting decisions.",
        agent=decision_logger,
        async_execution=True
    )

    # 11. Create Formatter agent
    formatter = Agent(
        role="Meeting Notes Formatter",
        goal="Combine the three task results into well-organized meeting notes.",
        backstory="You prepare professional, readable meeting records.",
        llm=llm,
        verbose=True
    )

    # 12. Create final formatting task
    format_task = Task(
        description="""
        Combine the results from the three previous tasks.

        Create Markdown notes with these sections:
        1. Meeting Summary
        2. Action Items (use a table with Task, Owner, Due Date)
        3. Decisions Made

        Do not invent missing information.
        """,
        expected_output="Complete meeting notes in Markdown format.",
        agent=formatter,
        context=[summary_task, action_task, decision_task]
    )

    # 13. Create Meeting Notes Crew
    meeting_crew = Crew(
        agents=[
            summarizer,
            action_finder,
            decision_logger,
            formatter
        ],
        tasks=[
            summary_task,
            action_task,
            decision_task,
            format_task
        ],
        process=Process.sequential,
        verbose=True
    )

    # 14. Run Crew synchronously
    result = meeting_crew.kickoff(
        inputs={"transcript": transcript}
    )

    # 15. Save final meeting notes
    report_path = "reports/meeting_notes.md"

    with open(report_path, "w", encoding="utf-8") as file:
        file.write(str(result))

    print("\nMeeting notes completed!")
    print(f"Report saved at: {report_path}")

    return str(result)
''',
    4: r'''
import os
import json
from pathlib import Path
from io import StringIO

import pandas as pd
from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import tool


# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

SALES_CSV_PATH = REPORTS_DIR / "sales.csv"


# 1. Custom Pandas analysis tool
@tool("Sales CSV Analyzer")
def analyze_sales_csv(query: str) -> str:
    """
    Read sales.csv and return actual statistics and sales totals.
    Use this tool to retrieve numerical facts for the report.
    """

    data = pd.read_csv(SALES_CSV_PATH)

    summary = {
        "rows": int(len(data)),
        "columns": list(data.columns),
        "missing_values": {
            k: int(v)
            for k, v in data.isnull().sum().items()
        },
        "numeric_statistics": json.loads(
            data.select_dtypes(include="number")
            .describe()
            .round(2)
            .to_json()
        ),
        "total_sales": float(data["Sales"].sum()),
        "average_sale": round(float(data["Sales"].mean()), 2),
        "sales_by_product": {
            k: float(v)
            for k, v in data.groupby("Product")["Sales"].sum().items()
        },
        "quantity_by_product": {
            k: int(v)
            for k, v in data.groupby("Product")["Quantity"].sum().items()
        }
    }

    return json.dumps(summary, indent=2)


# 2. Main project function
def run_data_report(input: str):

    # Load Gemini API key
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is missing. Check your root .env file."
        )

    llm = LLM(
        model="gemini/gemini-3.1-flash-lite-preview",
        api_key=api_key
    )

    # 3. Create sample sales.csv
        # 3. Read manually entered CSV data

    if not input or not input.strip():
        raise ValueError("Please provide sales data.")

    try:
        df = pd.read_csv(StringIO(input))
    except Exception as exc:
        raise ValueError(
            f"Invalid CSV data: {str(exc)}"
        )

    required_columns = ["Product", "Quantity", "Price"]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(
                f"Missing required column: {column}"
            )

    df["Quantity"] = pd.to_numeric(
        df["Quantity"], errors="raise"
    )

    df["Price"] = pd.to_numeric(
        df["Price"], errors="raise"
    )

    if "Date" not in df.columns:
        df["Date"] = "Not provided"

    df["Sales"] = df["Quantity"] * df["Price"]

    df.to_csv(SALES_CSV_PATH, index=False)

    print("Manual sales data saved successfully!")
    print(df.head())

    # 4. Agent 1: Data Analyst
    analyst = Agent(
        role="Data Analyst",
        goal="Calculate accurate statistics from the sales CSV.",
        backstory="You are skilled at pandas and numerical data analysis.",
        tools=[analyze_sales_csv],
        llm=llm,
        verbose=True
    )

    # 5. Agent 2: Insight Writer
    writer = Agent(
        role="Insight Writer",
        goal="Explain the three most important findings from sales data.",
        backstory="You turn data into clear and useful business insights.",
        llm=llm,
        verbose=True
    )

    # 6. Agent 3: Reviewer
    reviewer = Agent(
        role="Report Reviewer",
        goal="Check every reported number against the analyst's results.",
        backstory=(
            "You are careful about numerical accuracy "
            "and unsupported claims."
        ),
        llm=llm,
        verbose=True
    )

    # 7. Create tasks
    analysis_task = Task(
        description="""
        Analyze sales.csv using the Sales CSV Analyzer tool.
        Include the row count, missing values, total sales,
        average sale, and sales by product.
        Use the tool's actual results; do not guess numbers.
        """,
        expected_output=(
            "A structured report of verified sales statistics."
        ),
        agent=analyst
    )

    insight_task = Task(
        description="""
        Use the analyst's results to identify the top three findings.
        Explain which product generated the highest sales and why
        the findings matter. Do not invent data.
        """,
        expected_output="Three evidence-based business insights.",
        agent=writer,
        context=[analysis_task]
    )

    review_task = Task(
        description="""
        Review the statistics and insights against the analyst's results.
        Correct unsupported claims or inconsistent numbers.
        Return the corrected findings and a clear review note.
        """,
        expected_output=(
            "Reviewed findings with numerical accuracy checked."
        ),
        agent=reviewer,
        context=[analysis_task, insight_task]
    )

    # 8. Run the Crew
    data_crew = Crew(
        agents=[analyst, writer, reviewer],
        tasks=[analysis_task, insight_task, review_task],
        process=Process.sequential,
        verbose=True
    )

    result = data_crew.kickoff()

    # 9. Prepare final report
    analysis_output = (
        analysis_task.output.raw if analysis_task.output else ""
    )

    insight_output = (
        insight_task.output.raw if insight_task.output else ""
    )

    review_output = (
        review_task.output.raw if review_task.output else ""
    )

    report = f"""# Weekly Sales Report

## 1. Data Analysis

{analysis_output}

## 2. Top Three Insights

{insight_output}

## 3. Review and Validation

{review_output}
"""

    # 10. Save report
    report_path = REPORTS_DIR / "data_report.md"

    with open(report_path, "w", encoding="utf-8") as file:
        file.write(report)

    print("\n===== FINAL REPORT =====\n")
    print(report)
    print(f"\nReport saved at: {report_path}")

    return report
''',
    5: r'''
import os
import json
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel
from crewai import LLM
from crewai.flow.flow import Flow, start, listen, router, or_

load_dotenv(override=True)

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

# Gemini connection
api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    raise ValueError("GOOGLE_API_KEY not found in .env")
llm = LLM(
    model="gemini/gemini-3.1-flash-lite-preview",
    api_key=api_key
)


# 1. Define ticket state
class SupportTicketState(BaseModel):
    ticket_id: str = "TICKET-101"
    customer_name: str = "Rahul"
    issue_description: str = (
        "I was charged twice for my monthly subscription."
    )
    category: str = ""
    priority: str = ""
    resolution: str = ""


# 2. Create customer support flow
class CustomerSupportFlow(Flow[SupportTicketState]):

    @start()
    def receive_ticket(self):
        print("\n1. RECEIVED TICKET")
        print("Ticket ID:", self.state.ticket_id)
        print("Customer:", self.state.customer_name)
        print("Issue:", self.state.issue_description)

    @listen(receive_ticket)
    def categorize_ticket(self):
        print("\n2. CATEGORIZING TICKET...")

        prompt = f"""
        Categorize this customer support ticket.

        Issue: {self.state.issue_description}

        Choose exactly one category:
        billing, account_access, other

        Choose priority: high, medium, low.

        Return ONLY valid JSON:
        {{
            "category": "billing",
            "priority": "high"
        }}
        """

        response = llm.call(prompt)

        text = str(response).strip()
        text = text.replace("```json", "").replace("```", "").strip()

        data = json.loads(text)

        allowed_categories = {
            "billing", "account_access", "other"
        }
        allowed_priorities = {"high", "medium", "low"}

        category = data.get("category", "").lower()
        priority = data.get("priority", "medium").lower()

        if category not in allowed_categories:
            category = "other"

        if priority not in allowed_priorities:
            priority = "medium"

        self.state.category = category
        self.state.priority = priority

        print("Category:", self.state.category)
        print("Priority:", self.state.priority)

    @router(categorize_ticket)
    def route_by_category(self) -> Literal[
        "billing", "account_access", "other"
    ]:

        print("\n3. ROUTING TICKET...")

        if self.state.category == "billing":
            return "billing"
        elif self.state.category == "account_access":
            return "account_access"
        else:
            return "other"

    @listen("billing")
    def handle_billing(self):
        self.state.resolution = (
            "Billing team: verify the duplicate charge, "
            "check the transaction records, and initiate a refund "
            "if the duplicate payment is confirmed."
        )
        print("Billing handler selected.")

    @listen("account_access")
    def handle_access(self):
        self.state.resolution = (
            "Account support: verify the customer's identity "
            "and guide them through password recovery or account access."
        )
        print("Account access handler selected.")

    @listen("other")
    def handle_other(self):
        self.state.resolution = (
            "Technical support: investigate the reported issue, "
            "collect relevant error details, and provide troubleshooting."
        )
        print("General support handler selected.")

    @listen(or_(handle_billing, handle_access, handle_other))
    def resolve_ticket(self):

        print("\n4. FINAL SUPPORT RESULT")

        result = {
            "ticket_id": self.state.ticket_id,
            "customer_name": self.state.customer_name,
            "category": self.state.category,
            "priority": self.state.priority,
            "resolution": self.state.resolution
        }

        print(json.dumps(result, indent=2))
        return result


# 3. Function called by FastAPI
def run_customer_support(
    ticket_id="TICKET-101",
    customer_name="Rahul",
    issue_description="I was charged twice for my monthly subscription."
):

    flow = CustomerSupportFlow()

    flow.state.ticket_id = ticket_id
    flow.state.customer_name = customer_name
    flow.state.issue_description = issue_description

    result = flow.kickoff()

    REPORTS_DIR.mkdir(exist_ok=True)

    output_path = REPORTS_DIR / "support_result.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=2)

    return result
''',
    6: r'''import os
import re
import json
import pandas as pd

from pathlib import Path
from ddgs import DDGS
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from crewai import Agent, Task, Crew, LLM
from crewai.flow.flow import Flow, start, listen, router, or_


# ============================================================
# 1. ENVIRONMENT AND GEMINI API KEY
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[3]
PROJECT_ROOT = BASE_DIR

REPORTS_DIR = PROJECT_ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(PROJECT_ROOT / ".env", override=True)

api_key = (
    os.getenv("GOOGLE_API_KEY")
    or os.getenv("GEMINI_API_KEY")
)

if not api_key:
    raise ValueError(
        "GOOGLE_API_KEY not found. Please check your root .env file."
    )

os.environ["GEMINI_API_KEY"] = api_key

llm = LLM(
    model=os.getenv(
        "GEMINI_MODEL",
        "gemini/gemini-3.1-flash-lite"
    ),
    api_key=api_key
)
SHORTLIST_SCORE = 7


# ============================================================
# 2. DDGS JOB SKILLS SEARCH
# ============================================================

def search_job_skills(query):
    try:
        results = DDGS().text(query, max_results=5)

        return json.dumps(
            [
                {
                    "title": x.get("title", ""),
                    "description": x.get("body", ""),
                    "url": x.get("href", "")
                }
                for x in (results or [])
            ],
            ensure_ascii=False
        )

    except Exception as e:
        return f"DDGS search unavailable: {e}"


# ============================================================
# 3. PARSE GEMINI JSON
# ============================================================

def parse_json(response):

    text = str(response).strip()

    text = re.sub(
        r"^```(?:json)?\s*",
        "",
        text
    )

    text = re.sub(
        r"\s*```$",
        "",
        text
    )

    try:
        return json.loads(text)

    except json.JSONDecodeError:

        match = re.search(
            r"\{.*\}",
            text,
            re.S
        )

        if match:
            return json.loads(match.group())

        raise ValueError("Gemini did not return valid JSON.")


# ============================================================
# 4. FLOW STATE
# ============================================================

class ResumeState(BaseModel):

    resume_name: str = ""
    resume_text: str = ""

    job_title: str = ""
    job_description: str = ""

    score: int = 0
    summary: str = ""

    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)

    review_note: str = ""
    decision: str = ""
    email_draft: str = ""


# ============================================================
# 5. RESUME SCREENING FLOW
# ============================================================

class ResumeScreeningFlow(Flow[ResumeState]):

    @start()
    def load_resumes(self):

        print("\nLoading:", self.state.resume_name)

        return self.state.resume_name


    @listen(load_resumes)
    def score_resume(self, resume_name):

        print("Researching job skills using DDGS...")

        research = search_job_skills(
            f"{self.state.job_title} required skills job role"
        )

        prompt = f"""
Compare this resume against the job description.

JOB TITLE:
{self.state.job_title}

JOB DESCRIPTION:
{self.state.job_description}

RESUME:
{self.state.resume_text[:15000]}

PUBLIC JOB SKILLS RESEARCH:
{research[:4000]}

The job description is the main evaluation standard.
Web research is supplementary.

Return ONLY valid JSON:

{{
    "score": 0,
    "summary": "brief evidence-based summary",
    "strengths": ["relevant evidence"],
    "gaps": ["requirements not evidenced"],
    "review_note": "what a human should verify"
}}

Score must be an integer from 0 to 10.

Do not invent skills or qualifications.
Missing evidence does not prove lack of ability.
Do not score protected or personal characteristics.
The result is for human review only.
"""

        data = parse_json(llm.call(prompt))

        self.state.score = max(
            0,
            min(10, int(data.get("score", 0)))
        )

        self.state.summary = str(
            data.get("summary", "")
        )

        self.state.strengths = [
            str(x) for x in data.get("strengths", [])
        ]

        self.state.gaps = [
            str(x) for x in data.get("gaps", [])
        ]

        self.state.review_note = str(
            data.get("review_note", "")
        )

        print("Score:", self.state.score, "/ 10")

        return self.state.score


    @router(score_resume)
    def check_score(self, score):

        if score >= SHORTLIST_SCORE:
            return "shortlist"

        return "review"


    # --------------------------------------------------------
    # SHORTLIST BRANCH
    # --------------------------------------------------------

    @listen("shortlist")
    def shortlist_summary(self):

        agent = Agent(
            role="Resume Summary Specialist",

            goal="Summarize relevant resume strengths and gaps.",

            backstory=(
                "You prepare accurate, concise recruiter "
                "review summaries."
            ),

            llm=llm,
            verbose=False
        )

        task = Task(
            description=f"""
Prepare a concise summary for human review.

Job: {self.state.job_title}

Score: {self.state.score}/10

Analysis: {self.state.summary}

Strengths: {self.state.strengths}

Gaps: {self.state.gaps}

Do not invent facts or make a final hiring decision.
""",

            expected_output="Concise resume review summary.",

            agent=agent
        )

        result = Crew(
            agents=[agent],
            tasks=[task],
            verbose=False
        ).kickoff()

        self.state.summary = str(result)

        self.state.decision = "Shortlist for human review"

        return self.state.decision


    # --------------------------------------------------------
    # FURTHER REVIEW BRANCH
    # --------------------------------------------------------

    @listen("review")
    def draft_rejection(self):

        agent = Agent(
            role="Recruitment Email Assistant",

            goal="Prepare a respectful recruitment email draft.",

            backstory=(
                "You write neutral and professional "
                "recruitment messages."
            ),

            llm=llm,
            verbose=False
        )

        task = Task(
            description=f"""
Draft a polite email for a recruiter to review.

Job: {self.state.job_title}

Do not claim the candidate is unsuitable based solely
on an automated score.

Do not invent facts.

Make clear this is only a draft for human review.
""",

            expected_output=(
                "Email subject and body for recruiter review."
            ),

            agent=agent
        )

        self.state.email_draft = str(
            Crew(
                agents=[agent],
                tasks=[task],
                verbose=False
            ).kickoff()
        )

        self.state.decision = "Further human review"

        self.state.review_note += (
            " Human review is required before any decision."
        )

        return self.state.decision


    # --------------------------------------------------------
    # SAVE RESULTS
    # --------------------------------------------------------

    @listen(or_(shortlist_summary, draft_rejection))
    def save_results(self):

        return {
            "Resume": self.state.resume_name,
            "Score": self.state.score,
            "Decision": self.state.decision,
            "Summary": self.state.summary,
            "Strengths": "; ".join(self.state.strengths),
            "Skill Gaps": "; ".join(self.state.gaps),
            "Review Notes": self.state.review_note,
            "Email Draft": self.state.email_draft
        }


# ============================================================
# 6. RUN RESUME SCREENING USING PASTED TEXT
# ============================================================

def run_resume_screening_text(
    job_title,
    job_description,
    resume_name,
    resume_text
):

    if not job_title.strip():
        raise ValueError("Please provide a job title.")

    if not job_description.strip():
        raise ValueError("Please provide a job description.")

    if not resume_text.strip():
        raise ValueError("Please provide resume text.")

    flow = ResumeScreeningFlow()

    flow.state.resume_name = resume_name
    flow.state.resume_text = resume_text
    flow.state.job_title = job_title
    flow.state.job_description = job_description

    output = flow.kickoff()

    if isinstance(output, dict):

        result = output

    else:

        result = {
            "Resume": flow.state.resume_name,
            "Score": flow.state.score,
            "Decision": flow.state.decision,
            "Summary": flow.state.summary,
            "Strengths": "; ".join(flow.state.strengths),
            "Skill Gaps": "; ".join(flow.state.gaps),
            "Review Notes": flow.state.review_note,
            "Email Draft": flow.state.email_draft
        }

    results_df = pd.DataFrame([result])

    csv_path = REPORTS_DIR / "results.csv"

    results_df.to_csv(
        csv_path,
        index=False
    )

    return {
        "total_resumes": 1,
        "results": result,
        "csv_file": str(csv_path)
    }
''',
    7: r'''
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from crewai import Agent, Task, Crew, LLM
from crewai.tools import tool
from crewai.flow.flow import Flow, start, listen, router, or_
from ddgs import DDGS


# 1. API KEY SETUP
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env", override=True)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")


# 2. SCHEMAS
class BugAnalysis(BaseModel):
    severity: str = Field(
        description="Severity: Critical, High, Medium, or Low"
    )
    suspected_component: str = Field(
        description="Component likely affected"
    )
    reproduction_steps: List[str] = Field(
        description="Steps to reproduce"
    )
    immediate_action: str = Field(
        description="Next action"
    )


class FeatureStory(BaseModel):
    user_story: str = Field(description="User story")
    acceptance_criteria: List[str] = Field(
        description="Acceptance criteria"
    )


class DocAnswer(BaseModel):
    direct_answer: str = Field(description="Answer")
    sources: List[str] = Field(description="Sources")


class BugTriageState(BaseModel):
    issue_title: str = ""
    issue_body: str = ""
    classified_type: str = ""
    triage_output: str = ""
    final_reply: str = ""


# 3. SEARCH TOOL
@tool("DuckDuckGo Search")
def duckduckgo_search(query: str) -> str:
    """Search the web and technical documentation using DuckDuckGo."""
    try:
        results = DDGS().text(query, max_results=3)

        output = [
            f"Title: {r['title']}\n"
            f"Link: {r['href']}\n"
            f"Summary: {r['body']}"
            for r in results
        ]

        return "\n\n".join(output) if output else "No results found."

    except Exception as e:
        return f"Search failed: {e}"


# 4. LLM
llm = LLM(
    model="gemini/gemini-3.1-flash-lite-preview",
    api_key=api_key,
    temperature=0.2,
)


# 5. BUG TRIAGE FLOW
class BugTriageFlow(Flow[BugTriageState]):

    @start()
    def read_issue(self):
        print(f"\n[1/4] Reading Issue: '{self.state.issue_title}'")

        return {
            "title": self.state.issue_title,
            "body": self.state.issue_body
        }

    @listen(read_issue)
    def classify_issue(self):
        print("[2/4] Classifying issue with direct LLM call...")

        prompt = (
            "Classify this issue strictly as one word: "
            "'bug', 'feature', or 'question'.\n"
            f"Title: {self.state.issue_title}\n"
            f"Body: {self.state.issue_body}"
        )

        response = llm.call(
            messages=[{"role": "user", "content": prompt}]
        ).strip().lower()

        if "bug" in response:
            self.state.classified_type = "bug"
        elif "feature" in response:
            self.state.classified_type = "feature"
        else:
            self.state.classified_type = "question"

        print(
            f"Result: Classified as "
            f"'{self.state.classified_type}'"
        )

        return self.state.classified_type

    @router(classify_issue)
    def route_type(self):
        return self.state.classified_type

    @listen("bug")
    def run_bug_crew(self):
        print("[3/4] Running Bug Crew...")

        agent = Agent(
            role="QA Engineer",
            goal="Identify root causes and reproduction steps",
            backstory="Senior QA engineer triaging incoming bugs.",
            llm=llm,
            verbose=True,
        )

        task = Task(
            description=(
                f"Analyze bug report:\n"
                f"Title: {self.state.issue_title}\n"
                f"Body: {self.state.issue_body}"
            ),
            expected_output="Structured severity and steps.",
            agent=agent,
            output_pydantic=BugAnalysis,
        )

        crew = Crew(
            agents=[agent],
            tasks=[task],
            verbose=True
        )

        res = crew.kickoff()
        data: BugAnalysis = res.pydantic

        if data is None:
            raise ValueError("Bug analysis did not return structured output.")

        self.state.triage_output = (
            f"**Severity:** {data.severity}\n"
            f"**Component:** {data.suspected_component}\n"
            f"**Action:** {data.immediate_action}\n"
            f"**Steps:**\n"
            + "\n".join(f"- {s}" for s in data.reproduction_steps)
        )

        return self.state.triage_output

    @listen("feature")
    def run_feature_crew(self):
        print("[3/4] Running Feature Crew...")

        agent = Agent(
            role="Product Manager",
            goal="Turn feature requests into user stories",
            backstory="Agile PM writing clear user stories.",
            llm=llm,
            verbose=True,
        )

        task = Task(
            description=(
                f"Create a user story for:\n"
                f"Title: {self.state.issue_title}\n"
                f"Body: {self.state.issue_body}"
            ),
            expected_output="Agile user story with acceptance criteria.",
            agent=agent,
            output_pydantic=FeatureStory,
        )

        crew = Crew(
            agents=[agent],
            tasks=[task],
            verbose=True
        )

        res = crew.kickoff()
        data: FeatureStory = res.pydantic

        if data is None:
            raise ValueError("Feature analysis did not return structured output.")

        self.state.triage_output = (
            f"**User Story:** {data.user_story}\n"
            f"**Criteria:**\n"
            + "\n".join(f"- {c}" for c in data.acceptance_criteria)
        )

        return self.state.triage_output

    @listen("question")
    def run_answer_crew(self):
        print("[3/4] Running Answer Crew with DuckDuckGo Search...")

        agent = Agent(
            role="Support Specialist",
            goal="Answer user queries using search",
            backstory="Technical documentation expert.",
            tools=[duckduckgo_search],
            llm=llm,
            verbose=True,
        )

        task = Task(
            description=(
                f"Answer this query using web search:\n"
                f"Title: {self.state.issue_title}\n"
                f"Body: {self.state.issue_body}"
            ),
            expected_output="Direct answer and reference sources.",
            agent=agent,
            output_pydantic=DocAnswer,
        )

        crew = Crew(
            agents=[agent],
            tasks=[task],
            verbose=True
        )

        res = crew.kickoff()
        data: DocAnswer = res.pydantic

        if data is None:
            raise ValueError("Question answer did not return structured output.")

        self.state.triage_output = (
            f"{data.direct_answer}\n\n"
            f"**Sources:**\n"
            + "\n".join(f"- {s}" for s in data.sources)
        )

        return self.state.triage_output

    @listen(or_(run_bug_crew, run_feature_crew, run_answer_crew))
    def post_reply(self, triage_result):
        print("\n[4/4] Formatting final reply...")

        self.state.final_reply = (
            f"### Triage Report\n"
            f"**Label:** `{self.state.classified_type.upper()}`\n\n"
            f"{triage_result}"
        )

        return self.state.final_reply


# 6. FUNCTION FOR FASTAPI
def run_bug_triage(issue_title: str, issue_body: str):

    if not issue_title.strip() or not issue_body.strip():
        raise ValueError("Both issue_title and issue_body are required.")

    flow = BugTriageFlow()

    output = flow.kickoff(
        inputs={
            "issue_title": issue_title,
            "issue_body": issue_body
        }
    )

    return output
''',
    8: r'''
import os
import re
import urllib.request
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from crewai import Agent, Task, Crew, LLM
from crewai.flow.flow import Flow, start, listen, and_


# 1. API KEY SETUP
ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env", override=True)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")

# Disable accidental OpenAI fallback
os.environ.pop("OPENAI_API_KEY", None)
os.environ["GEMINI_API_KEY"] = api_key


# 2. SCHEMAS
class LinkedInPost(BaseModel):
    hook: str = Field(description="Attention-grabbing first line")
    body: str = Field(description="Core post content, roughly 150 words")
    call_to_action: str = Field(description="Discussion CTA")
    hashtags: List[str] = Field(description="3-5 hashtags")


class TwitterThread(BaseModel):
    tweets: List[str] = Field(
        description="List of 6 numbered tweets, each under 280 chars"
    )


class NewsletterDraft(BaseModel):
    subject_line: str = Field(description="Catchy email subject line")
    intro: str = Field(description="Introductory paragraph")
    bullet_points: List[str] = Field(
        description="Exactly 3 key actionable takeaways"
    )
    closing_takeaway: str = Field(description="Final thought")


class ContentRepurposingState(BaseModel):
    article_input: str = ""
    article_text: str = ""
    extracted_points: str = ""
    linkedin_content: str = ""
    twitter_content: str = ""
    newsletter_content: str = ""
    saved_files: List[str] = []


# 3. LLM CONFIGURATION
llm = LLM(
    model="gemini/gemini-3.1-flash-lite-preview",
    api_key=api_key,
    temperature=0.4,
)


# 4. CONTENT REPURPOSING FLOW
class ContentRepurposingFlow(Flow[ContentRepurposingState]):

    @start()
    def load_article(self):
        print("\n[1/4] Loading article...")

        src = self.state.article_input.strip()

        if src.startswith("http://") or src.startswith("https://"):
            try:
                req = urllib.request.Request(
                    src,
                    headers={"User-Agent": "Mozilla/5.0"}
                )

                with urllib.request.urlopen(req, timeout=10) as response:
                    clean_text = re.sub(
                        r"<[^<]+?>",
                        " ",
                        response.read().decode(
                            "utf-8", errors="ignore"
                        )
                    )

                    self.state.article_text = (
                        " ".join(clean_text.split())[:8000]
                    )

            except Exception as e:
                print(f"URL fetch failed ({e}), using direct text.")
                self.state.article_text = src

        elif os.path.exists(src):
            with open(src, "r", encoding="utf-8") as f:
                self.state.article_text = f.read()

        else:
            self.state.article_text = src

        print(
            f"Article loaded "
            f"({len(self.state.article_text.split())} words)."
        )

        return self.state.article_text

    @listen(load_article)
    def extract_points(self):
        print("[2/4] Extracting key insights using Direct LLM call...")

        prompt = (
            "Read the following article and extract the top 5 core "
            "insights, key metrics, and practical takeaways.\n"
            "Format as clear bullet points.\n\n"
            f"Article:\n{self.state.article_text[:6000]}"
        )

        response = llm.call(
            messages=[{"role": "user", "content": prompt}]
        )

        self.state.extracted_points = response

        print("Key points extracted successfully.")

        return self.state.extracted_points

    # PARALLEL CREW 1: LINKEDIN
    @listen(extract_points)
    def run_linkedin_crew(self):
        print("[LinkedIn Crew] Drafting post...")

        agent = Agent(
            role="LinkedIn Content Strategist",
            goal="Write an engaging ~150-word LinkedIn post",
            backstory="You write viral B2B LinkedIn posts using strong hooks.",
            llm=llm,
            memory=False,
            allow_delegation=False,
            verbose=True,
        )

        task = Task(
            description=(
                "Transform these points into a LinkedIn post:\n"
                f"{self.state.extracted_points}"
            ),
            expected_output=(
                "Structured LinkedIn post with hook, ~150 word body, "
                "CTA, and hashtags."
            ),
            agent=agent,
            output_pydantic=LinkedInPost,
        )

        crew = Crew(
            agents=[agent],
            tasks=[task],
            memory=False,
            cache=False,
            verbose=True
        )

        res = crew.kickoff()
        data: LinkedInPost = res.pydantic

        if data is None:
            raise ValueError("LinkedIn crew returned no structured output.")

        formatted = (
            f"{data.hook}\n\n"
            f"{data.body}\n\n"
            f"{data.call_to_action}\n\n"
            f"{' '.join('#' + h.strip('#') for h in data.hashtags)}"
        )

        self.state.linkedin_content = formatted

        return formatted

    # PARALLEL CREW 2: TWITTER
    @listen(extract_points)
    def run_twitter_crew(self):
        print("[Twitter Crew] Drafting 6-tweet thread...")

        agent = Agent(
            role="Twitter Ghostwriter",
            goal="Create a 6-tweet thread explaining complex ideas simply",
            backstory="You write viral tech threads with high engagement.",
            llm=llm,
            memory=False,
            allow_delegation=False,
            verbose=True,
        )

        task = Task(
            description=(
                "Convert these insights into exactly 6 tweets:\n"
                f"{self.state.extracted_points}"
            ),
            expected_output=(
                "List of 6 numbered tweets under 280 characters each."
            ),
            agent=agent,
            output_pydantic=TwitterThread,
        )

        crew = Crew(
            agents=[agent],
            tasks=[task],
            memory=False,
            cache=False,
            verbose=True
        )

        res = crew.kickoff()
        data: TwitterThread = res.pydantic

        if data is None:
            raise ValueError("Twitter crew returned no structured output.")

        formatted = "\n\n---\n\n".join(data.tweets)

        self.state.twitter_content = formatted

        return formatted

    # PARALLEL CREW 3: NEWSLETTER
    @listen(extract_points)
    def run_newsletter_crew(self):
        print("[Newsletter Crew] Drafting email edition...")

        agent = Agent(
            role="Newsletter Editor",
            goal="Craft an executive newsletter section with intro and 3 takeaways",
            backstory="You edit a high-converting weekly tech newsletter.",
            llm=llm,
            memory=False,
            allow_delegation=False,
            verbose=True,
        )

        task = Task(
            description=(
                "Draft a newsletter edition using these key points:\n"
                f"{self.state.extracted_points}"
            ),
            expected_output=(
                "Subject line, intro paragraph, and 3 key bullets."
            ),
            agent=agent,
            output_pydantic=NewsletterDraft,
        )

        crew = Crew(
            agents=[agent],
            tasks=[task],
            memory=False,
            cache=False,
            verbose=True
        )

        res = crew.kickoff()
        data: NewsletterDraft = res.pydantic

        if data is None:
            raise ValueError("Newsletter crew returned no structured output.")

        bullets_formatted = "\n".join(
            f"- {b}" for b in data.bullet_points
        )

        formatted = (
            f"Subject: {data.subject_line}\n\n"
            f"{data.intro}\n\n"
            f"**Key Takeaways:**\n{bullets_formatted}\n\n"
            f"{data.closing_takeaway}"
        )

        self.state.newsletter_content = formatted

        return formatted

    # CONFLUENCE GATE: WAIT FOR ALL THREE CREWS
    @listen(and_(
        run_linkedin_crew,
        run_twitter_crew,
        run_newsletter_crew
    ))
    def publish_pack(self, *args, **kwargs):
        print("\n[4/4] All 3 crews finished! Saving 3 files...")

        output_dir = ROOT_DIR / "reports"
        output_dir.mkdir(parents=True, exist_ok=True)

        linkedin_path = output_dir / "linkedin_post.md"
        twitter_path = output_dir / "twitter_thread.md"
        newsletter_path = output_dir / "newsletter.md"

        with open(linkedin_path, "w", encoding="utf-8") as f:
            f.write(self.state.linkedin_content)

        with open(twitter_path, "w", encoding="utf-8") as f:
            f.write(self.state.twitter_content)


        with open(newsletter_path, "w", encoding="utf-8") as f:
            f.write(self.state.newsletter_content)

        self.state.saved_files = [
            str(linkedin_path),
            str(twitter_path),
            str(newsletter_path)
        ]

        return (
            "Content Repurposing Pack Published!\n\n"
            "Saved files:\n"
            f"- {linkedin_path}\n"
            f"- {twitter_path}\n"
            f"- {newsletter_path}\n\n"
            "================ PREVIEWS ================\n\n"
            f"LinkedIn:\n{self.state.linkedin_content[:250]}...\n\n"
            f"Twitter Thread:\n{self.state.twitter_content[:250]}...\n\n"
            f"Newsletter:\n{self.state.newsletter_content[:250]}...\n"
        )


# 5. FUNCTION FOR FASTAPI
def run_content_repurposing(article_input: str):

    if not article_input.strip():
        raise ValueError("Article text or URL is required.")

    flow = ContentRepurposingFlow()

    result = flow.kickoff(
        inputs={"article_input": article_input}
    )

    return {
        "result": result,
        "saved_files": flow.state.saved_files,
        "linkedin_content": flow.state.linkedin_content,
        "twitter_content": flow.state.twitter_content,
        "newsletter_content": flow.state.newsletter_content
    }
''',
    9: r'''
import os
import re
import csv
import urllib.request
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
from pydantic import BaseModel
from crewai import Agent, Task, Crew, LLM
from crewai.tools import tool
from crewai.flow.flow import Flow, start, listen, router, or_


# -------------------------------------------------------------
# 1. LOCAL API KEY SETUP
# -------------------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env", override=True)

api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY1")

if not api_key:
    raise ValueError("GEMINI_API_KEY is missing from the .env file.")

os.environ["GEMINI_API_KEY1"] = api_key
os.environ.pop("OPENAI_API_KEY", None)

print("Gemini API key loaded.", flush=True)


# -------------------------------------------------------------
# 2. PYDANTIC STATE SCHEMA
# -------------------------------------------------------------

class LeadQualificationState(BaseModel):
    lead_name: str = ""
    lead_company: str = ""
    lead_website: str = ""
    website_content: str = ""
    enriched_summary: str = ""
    lead_score: str = ""
    action_summary: str = ""
    final_output: str = ""


# -------------------------------------------------------------
# 3. WEBSITE SCRAPER TOOL
# -------------------------------------------------------------

@tool("Scrape Website")
def scrape_website_tool(url: str) -> str:
    """Scrapes raw text from a company homepage."""

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urllib.request.urlopen(req, timeout=6) as response:
            html = response.read().decode(
                "utf-8", errors="ignore"
            )

            text = re.sub(r"<[^<]+?>", " ", html)
            cleaned = " ".join(text.split())

            return cleaned[:3000] if cleaned else "Empty page content."

    except Exception as e:
        return (
            f"Unable to reach website directly ({e}). "
            "Use available domain knowledge to evaluate."
        )


# -------------------------------------------------------------
# 4. LLM CONFIGURATION
# -------------------------------------------------------------

llm = LLM(
    model="gemini/gemini-3.1-flash-lite-preview",
    api_key=api_key,
    temperature=0.2,
)


# -------------------------------------------------------------
# 5. LEAD QUALIFICATION FLOW
# -------------------------------------------------------------

class LeadQualificationFlow(Flow[LeadQualificationState]):

    @start()
    def capture_lead(self):
        """Captures initial inbound lead parameters."""

        print(
            f"\n[1/4] [Capture Lead] Processing "
            f"{self.state.lead_name} @ "
            f"{self.state.lead_company} "
            f"({self.state.lead_website})",
            flush=True
        )

        return {
            "name": self.state.lead_name,
            "company": self.state.lead_company,
            "website": self.state.lead_website
        }

    @listen(capture_lead)
    def enrich_lead(self, *args, **kwargs):
        """Scrapes the website and summarizes business offerings."""

        print(
            "[2/4] [Enrich Crew] Scraping company website...",
            flush=True
        )

        agent = Agent(
            role="Sales Intelligence Analyst",
            goal=(
                "Extract what the company does, its target market "
                "and product offerings."
            ),
            backstory=(
                "You research B2B websites to give sales reps "
                "immediate context."
            ),
            tools=[scrape_website_tool],
            llm=llm,
            function_calling_llm=llm,
            memory=False,
            allow_delegation=False,
            verbose=True
        )

        task = Task(
            description=(
                f"Analyze the website for {self.state.lead_company} "
                f"at {self.state.lead_website}.\n"
                "Use the 'Scrape Website' tool to inspect the homepage.\n"
                "Provide a 3-sentence summary of:\n"
                "1. What product/service they sell\n"
                "2. Who their customers are\n"
                "3. Whether they look like an established enterprise, "
                "growing startup, or small hobbyist."
            ),
            expected_output="A 3-sentence company summary.",
            agent=agent
        )

        crew = Crew(
            agents=[agent],
            tasks=[task],
            memory=False,
            cache=False,
            verbose=True
        )

        res = crew.kickoff()

        self.state.enriched_summary = res.raw

        return self.state.enriched_summary

    @router(enrich_lead)
    def score_lead(self, *args, **kwargs):
        """Classifies the lead as hot, warm or cold."""

        print(
            "[3/4] [Score Lead] Evaluating ICP fit...",
            flush=True
        )

        prompt = f"""
        Classify this lead into strictly one category:

        - 'hot': High value, clear B2B enterprise fit with budget/scale.
        - 'warm': Growing mid-market or startup that needs nurturing.
        - 'cold': Irrelevant domain, personal blog, or student.

        Company: {self.state.lead_company}
        Website: {self.state.lead_website}

        Enriched Info:
        {self.state.enriched_summary}

        Respond ONLY with a single word:
        'hot', 'warm', or 'cold'.
        """

        response = str(
            llm.call(
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
        ).strip().lower()

        if "hot" in response:
            self.state.lead_score = "hot"

        elif "warm" in response:
            self.state.lead_score = "warm"

        else:
            self.state.lead_score = "cold"

        print(
            f"Decision: Lead scored as "
            f"{self.state.lead_score.upper()}",
            flush=True
        )

        return self.state.lead_score

    # ---------------------------------------------------------
    # BRANCH 1: HOT LEAD
    # ---------------------------------------------------------

    @listen("hot")
    def run_outreach_crew(self):

        print(
            "[Outreach Crew] Drafting personalized email...",
            flush=True
        )

        agent = Agent(
            role="Enterprise Account Executive",
            goal="Write a personalized, concise B2B cold outreach email.",
            backstory=(
                "You write high-converting executive emails tailored "
                "to the prospect's actual business."
            ),
            llm=llm,
            function_calling_llm=llm,
            memory=False,
            allow_delegation=False,
            verbose=True
        )

        task = Task(
            description=(
                f"Draft a personalized email to "
                f"{self.state.lead_name} at "
                f"{self.state.lead_company}.\n"
                f"Use this research:\n"
                f"{self.state.enriched_summary}\n\n"
                "Requirements:\n"
                "- Punchy subject line referencing their company\n"
                "- Specifically mention what they do\n"
                "- 1 clear value proposition\n"
                "- Friendly, low-friction CTA (15-min call)"
            ),
            expected_output="Personalized cold outreach email.",
            agent=agent
        )

        crew = Crew(
            agents=[agent],
            tasks=[task],
            memory=False,
            cache=False,
            verbose=True
        )

        res = crew.kickoff()

        self.state.action_summary = (
            "**Status:** Hot Lead\n"
            "**Action:** Personalized Outreach Drafted\n\n"
            f"{res.raw}"
        )

        return self.state.action_summary

    # ---------------------------------------------------------
    # BRANCH 2: WARM LEAD
    # ---------------------------------------------------------

    @listen("warm")
    def add_to_nurture(self):

        print(
            "[Nurture Step] Enrolling in weekly tips sequence...",
            flush=True
        )

        self.state.action_summary = (
            "**Status:** Warm Lead\n"
            "**Action:** Enrolled in Weekly B2B Growth Newsletter\n"
            "- Segment: mid-market-prospects\n"
            "- Scheduled Email: "
            "'5 Ways to Automate Workflows in 2025'"
        )

        return self.state.action_summary

    # ---------------------------------------------------------
    # BRANCH 3: COLD LEAD
    # ---------------------------------------------------------

    @listen("cold")
    def archive_lead(self):

        print(
            "[Archive Step] Archiving cold lead...",
            flush=True
        )

        self.state.action_summary = (
            "**Status:** Cold Lead\n"
            "**Action:** Archived to CRM Archive\n"
            "- Reason: Below qualification criteria."
        )

        return self.state.action_summary

    # ---------------------------------------------------------
    # CONFLUENCE GATE
    # ---------------------------------------------------------

    @listen(
        or_(
            run_outreach_crew,
            add_to_nurture,
            archive_lead
        )
    )
    def log_lead(self, *args, **kwargs):
        """Appends the qualification decision to leads.csv."""

        print(
            "\n[4/4] [Log Lead] Writing entry to leads.csv...",
            flush=True
        )

        reports_dir = ROOT_DIR / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)

        csv_file = reports_dir / "leads.csv"
        file_exists = csv_file.exists()

        with open(
            csv_file,
            mode="a",
            newline="",
            encoding="utf-8"
        ) as f:

            writer = csv.writer(f)

            if not file_exists:
                writer.writerow([
                    "Timestamp",
                    "Lead Name",
                    "Company",
                    "Website",
                    "Score"
                ])

            writer.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                self.state.lead_name,
                self.state.lead_company,
                self.state.lead_website,
                self.state.lead_score.upper()
            ])

        self.state.final_output = (
            "### Lead Qualification Summary\n\n"
            f"**Lead:** {self.state.lead_name} "
            f"({self.state.lead_company})\n"
            f"**Website:** {self.state.lead_website}\n"
            f"**Assigned Tier:** `{self.state.lead_score.upper()}`\n\n"
            f"{self.state.action_summary}\n\n"
            "---\n"
            "Saved to `reports/leads.csv`"
        )

        return self.state.final_output


# -------------------------------------------------------------
# 6. FUNCTION FOR FASTAPI
# -------------------------------------------------------------

def run_lead_qualification(
    lead_name: str,
    lead_company: str,
    lead_website: str
):

    if not lead_name.strip():
        raise ValueError("Lead name is required.")

    if not lead_company.strip():
        raise ValueError("Lead company is required.")

    if not lead_website.strip():
        raise ValueError("Lead website is required.")

    flow = LeadQualificationFlow()

    result = flow.kickoff(
        inputs={
            "lead_name": lead_name,
            "lead_company": lead_company,
            "lead_website": lead_website
        }
    )

    return {
        "result": str(result),
        "lead_score": flow.state.lead_score,
        "enriched_summary": flow.state.enriched_summary,
        "action_summary": flow.state.action_summary,
        "final_output": flow.state.final_output,
        "csv_file": str(ROOT_DIR / "reports" / "leads.csv")
    }
''',
    10: r'''
import os
import re
from pathlib import Path
from datetime import datetime

from dotenv import load_dotenv
from pydantic import BaseModel
from ddgs import DDGS

from crewai import Agent, Task, Crew, LLM, Process
from crewai.tools import tool

from crewai.flow import (
    Flow,
    start,
    listen,
    or_,
    router,
    human_feedback,
    HumanFeedbackProvider,
    HumanFeedbackPending,
    PendingFeedbackContext
)


# ============================================================
# 1. GEMINI API KEY SETUP
# ============================================================

ROOT_DIR = Path(__file__).resolve().parents[2]
REPORTS_DIR = ROOT_DIR / "reports"

REPORTS_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(ROOT_DIR / ".env", override=True)

raw_key = (
    os.environ.get("GEMINI_API_KEY")
    or os.environ.get("GEMINI_API_KEY1")
    or ""
)

if not raw_key:
    raise ValueError("Gemini API key not found in .env file.")

cleaned_key_parts = [
    line.strip()
    for line in raw_key.replace("\r", "").split("\n")
    if line.strip()
]

unique_keys = list(dict.fromkeys(cleaned_key_parts))
api_key = unique_keys[0]

os.environ["GEMINI_API_KEY"] = api_key
os.environ["GEMINI_API_KEY1"] = api_key
os.environ.pop("OPENAI_API_KEY", None)

print("Gemini API key loaded successfully!")


# ============================================================
# 2. GEMINI MODEL CONFIGURATION
# ============================================================

llm = LLM(
    model="gemini/gemini-3.1-flash-lite-preview",
    api_key=api_key,
    temperature=0.3
)


# ============================================================
# 3. FLOW STATE
# ============================================================

class ApprovalReportState(BaseModel):

    topic: str = ""
    audience: str = ""

    research_notes: str = ""
    draft: str = ""

    feedback: str = ""
    revision_count: int = 0

    status: str = "pending"
    final_report: str = ""
    report_file: str = ""


# ============================================================
# 4. DUCKDUCKGO SEARCH TOOL
# ============================================================

@tool("DuckDuckGo Web Search")
def duckduckgo_search(query: str) -> str:
    """Searches the web and returns relevant results with URLs."""

    try:
        results = DDGS().text(
            query,
            max_results=5
        )

        if not results:
            return "No search results found."

        formatted_results = []

        for item in results:

            title = item.get("title", "No title")
            body = item.get("body", "No description")
            url = item.get("href", "")

            formatted_results.append(
                f"""
                Title: {title}
                Description: {body}
                Source URL: {url}
                """
            )

        return "\n".join(formatted_results)

    except Exception as e:
        return f"Web search unavailable: {str(e)}"


# ============================================================
# 5. HUMAN FEEDBACK PROVIDER
# ============================================================

class APIReviewProvider(HumanFeedbackProvider):
    """Pauses the flow until feedback arrives through FastAPI."""

    def request_feedback(
        self,
        context: PendingFeedbackContext,
        flow: Flow
    ) -> str:

        print("\nHUMAN REVIEW REQUIRED")
        print("Flow ID:", context.flow_id)

        raise HumanFeedbackPending(
            context=context,
            callback_info={
                "review_endpoint": "/agent10/review"
            }
        )


review_provider = APIReviewProvider()


# ============================================================
# 6. APPROVAL REPORT FLOW
# ============================================================

class ApprovalReportFlow(Flow[ApprovalReportState]):

    # --------------------------------------------------------
    # STEP 1: COLLECT TOPIC
    # --------------------------------------------------------

    @start()
    def collect_topic(self):

        if not self.state.topic.strip():
            raise ValueError("Report topic cannot be empty.")

        if not self.state.audience.strip():
            self.state.audience = "General audience"

        print("\n" + "=" * 55)
        print("APPROVAL REPORT FLOW")
        print("=" * 55)

        print("TOPIC:", self.state.topic)
        print("AUDIENCE:", self.state.audience)

        return self.state.topic


    # --------------------------------------------------------
    # STEP 2: RESEARCH CREW - THREE AGENTS
    # --------------------------------------------------------

    @listen(collect_topic)
    def research_crew(self):

        print("\n[1/5] RESEARCH CREW ACTIVATED")

        researcher = Agent(
            role="Topic Research Specialist",
            goal=(
                "Collect accurate background information "
                "about the given topic."
            ),
            backstory=(
                "You are an expert researcher who finds "
                "reliable and relevant information."
            ),
            tools=[duckduckgo_search],
            llm=llm,
            memory=False,
            allow_delegation=False,
            verbose=True
        )

        analyst = Agent(
            role="Industry and Trend Analyst",
            goal=(
                "Identify important developments, trends "
                "and practical examples."
            ),
            backstory=(
                "You analyze industry developments and "
                "identify important patterns."
            ),
            tools=[duckduckgo_search],
            llm=llm,
            memory=False,
            allow_delegation=False,
            verbose=True
        )

        fact_checker = Agent(
            role="Fact Checking Specialist",
            goal=(
                "Verify important claims and identify "
                "reliable supporting sources."
            ),
            backstory=(
                "You are careful about accuracy, evidence "
                "and source credibility."
            ),
            tools=[duckduckgo_search],
            llm=llm,
            memory=False,
            allow_delegation=False,
            verbose=True
        )

        task1 = Task(
            description=f"""
            Research the topic:

            {self.state.topic}

            Target audience:
            {self.state.audience}

            Search for:
            1. Introduction and background.
            2. Important definitions.
            3. Key concepts.
            4. Relevant facts and examples.

            Include source URLs.
            Do not invent information.
            """,
            expected_output=(
                "Detailed background research with source URLs."
            ),
            agent=researcher
        )

        task2 = Task(
            description=f"""
            Analyze the topic:

            {self.state.topic}

            Identify:
            1. Current developments and trends.
            2. Important applications.
            3. Benefits and opportunities.
            4. Challenges and limitations.
            5. Relevant real-world examples.

            Search for supporting sources and include URLs.
            """,
            expected_output=(
                "A detailed analysis of trends, applications "
                "and challenges with source URLs."
            ),
            agent=analyst
        )

        task3 = Task(
            description=f"""
            Fact-check the research about:

            {self.state.topic}

            Review the findings from the previous researchers.

            Identify:
            1. Important claims that need verification.
            2. Reliable supporting sources.
            3. Any conflicting information.
            4. Missing or uncertain information.

            Include source URLs.
            Clearly identify claims that cannot be verified.
            """,
            expected_output=(
                "A fact-checking report with verified claims "
                "and source URLs."
            ),
            agent=fact_checker
        )

        research_crew = Crew(
            agents=[
                researcher,
                analyst,
                fact_checker
            ],
            tasks=[
                task1,
                task2,
                task3
            ],
            process=Process.sequential,
            memory=False,
            verbose=True
        )

        result = research_crew.kickoff()

        self.state.research_notes = str(result.raw)

        print("\nRESEARCH COMPLETED!")

        return self.state.research_notes


    # --------------------------------------------------------
    # STEP 3: WRITING CREW
    # --------------------------------------------------------

    @listen(research_crew)
    def writing_crew(self):

        print("\n[2/5] WRITING CREW ACTIVATED")

        writer = Agent(
            role="Professional Report Writer",
            goal=(
                "Create a well-structured, accurate "
                "and informative report."
            ),
            backstory=(
                "You are an experienced technical and "
                "business report writer."
            ),
            llm=llm,
            memory=False,
            allow_delegation=False,
            verbose=True
        )

        writing_task = Task(
            description=f"""
            Prepare a complete report on:

            TOPIC:
            {self.state.topic}

            TARGET AUDIENCE:
            {self.state.audience}

            RESEARCH MATERIAL:
            {self.state.research_notes}

            REPORT STRUCTURE:

            1. Title
            2. Executive Summary
            3. Introduction
            4. Background
            5. Main Discussion
            6. Important Findings
            7. Benefits and Applications
            8. Challenges and Limitations
            9. Conclusion
            10. References

            REQUIREMENTS:

            - Use clear professional language.
            - Organize the report using Markdown headings.
            - Use factual information from research.
            - Include source URLs in the references.
            - Do not invent statistics or citations.
            - Clearly mention information that could not
              be independently verified.
            """,
            expected_output=(
                "A complete professional Markdown report "
                "with references."
            ),
            agent=writer
        )

        writing_crew = Crew(
            agents=[writer],
            tasks=[writing_task],
            process=Process.sequential,
            memory=False,
            verbose=True
        )

        result = writing_crew.kickoff()

        self.state.draft = str(result.raw)

        print("\nFIRST REPORT DRAFT GENERATED!")

        return self.state.draft


    # --------------------------------------------------------
    # STEP 4A: APPROVED - PUBLISH REPORT
    # --------------------------------------------------------

    @listen("approved")
    def publish_report(self, result=None):

        print("\n[4/5] REPORT APPROVED!")

        self.state.status = "approved"
        self.state.final_report = self.state.draft

        filename = REPORTS_DIR / "final.md"

        with open(
            filename,
            "w",
            encoding="utf-8"
        ) as file:

            file.write(
                f"# {self.state.topic}\n\n"
                f"**Target Audience:** {self.state.audience}\n\n"
                f"**Approval Status:** Approved\n\n"
                f"**Published On:** "
                f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                f"---\n\n"
                f"{self.state.final_report}\n"
            )

        self.state.report_file = str(filename)

        print("\nREPORT SUCCESSFULLY PUBLISHED!")
        print("Saved as:", filename)

        return {
            "status": "approved",
            "report_file": str(filename)
        }


    # --------------------------------------------------------
    # STEP 4B: REVISION CREW
    # --------------------------------------------------------

    @listen("revise")
    def revision_crew(self, result=None):

        print("\n[REVISION] REVISION CREW ACTIVATED")

        self.state.revision_count += 1

        latest_feedback = self.state.feedback

        if not latest_feedback:
            latest_feedback = "Improve the report."

        print("\nREVIEWER FEEDBACK:")
        print(latest_feedback)

        reviser = Agent(
            role="Report Revision Specialist",
            goal=(
                "Improve the report according to the "
                "reviewer's feedback."
            ),
            backstory=(
                "You are an expert editor who improves "
                "accuracy, clarity, structure and completeness."
            ),
            llm=llm,
            memory=False,
            allow_delegation=False,
            verbose=True
        )

        revision_task = Task(
            description=f"""
            Revise the following report.

            TOPIC:
            {self.state.topic}

            TARGET AUDIENCE:
            {self.state.audience}

            CURRENT REPORT:
            {self.state.draft}

            HUMAN REVIEWER FEEDBACK:
            {latest_feedback}

            INSTRUCTIONS:

            1. Carefully understand the feedback.
            2. Make the requested corrections.
            3. Improve clarity and organization.
            4. Preserve useful existing information.
            5. Do not invent facts or references.
            6. Keep source URLs in the references.
            7. Return the COMPLETE revised report in Markdown.

            This is revision number:
            {self.state.revision_count}
            """,
            expected_output=(
                "The complete revised report in Markdown format."
            ),
            agent=reviser
        )

        revision_crew = Crew(
            agents=[reviser],
            tasks=[revision_task],
            process=Process.sequential,
            memory=False,
            verbose=True
        )

        result = revision_crew.kickoff()

        self.state.draft = str(result.raw)

        print("\nREPORT REVISED SUCCESSFULLY!")
        print("Revision count:", self.state.revision_count)

        return self.state.draft


    # --------------------------------------------------------
    # STEP 5: HUMAN REVIEW
    # --------------------------------------------------------

    @human_feedback(
        message=(
            "\nREVIEW THE REPORT ABOVE.\n"
            "Type APPROVE if the report is ready to publish.\n"
            "Type REVISE: followed by your requested changes "
            "if the report needs improvement."
        ),
        provider=review_provider
    )
    @listen(or_(writing_crew, revision_crew))
    def review_draft(self):

        print("\n[3/5] HUMAN REVIEW")
        print("Report version:", self.state.revision_count + 1)

        return self.state.draft


    # --------------------------------------------------------
    # STEP 5B: DIRECT PYTHON FEEDBACK ROUTER
    # --------------------------------------------------------

    @router("review_draft")
    def route_review(self, result):

        feedback = str(
            getattr(result, "feedback", "")
            or ""
        ).strip()

        normalized = feedback.lower().strip()

        print("\nREVIEWER DECISION:", feedback)

        # Reject negative approval phrases first
        negative_phrases = [
            "do not approve",
            "don't approve",
            "not approved",
            "not approve",
            "needs revision"
        ]

        if any(
            phrase in normalized
            for phrase in negative_phrases
        ):
            self.state.feedback = feedback
            return "revise"

        # Direct approval
        approval_phrases = [
            "approve",
            "approved",
            "publish",
            "accept",
            "looks good"
        ]

        if any(
            phrase in normalized
            for phrase in approval_phrases
        ):
            self.state.feedback = ""
            return "approved"

        # Revision request
        revision_phrases = [
            "revise",
            "revision",
            "improve",
            "change",
            "modify",
            "update"
        ]

        if any(
            phrase in normalized
            for phrase in revision_phrases
        ):

            if normalized.startswith("revise"):
                feedback = re.sub(
                    r"^revise\s*:?\s*",
                    "",
                    feedback,
                    flags=re.IGNORECASE
                ).strip()

            self.state.feedback = (
                feedback or "Improve the report."
            )

            return "revise"

        # Unclear feedback: safely request revision
        self.state.feedback = (
            feedback or "Please improve the report."
        )

        return "revise"


# ============================================================
# 7. START APPROVAL REPORT FLOW
# ============================================================

def run_approval_report(topic: str, audience: str):

    if not topic or not topic.strip():
        raise ValueError("Report topic cannot be empty.")

    flow = ApprovalReportFlow()

    flow.state.topic = topic.strip()

    flow.state.audience = (
        audience.strip()
        if audience and audience.strip()
        else "General audience"
    )

    result = flow.kickoff()

    if isinstance(result, HumanFeedbackPending):

        return {
            "status": "pending_review",
            "flow_id": result.context.flow_id,
            "topic": flow.state.topic,
            "audience": flow.state.audience,
            "draft": result.context.method_output,
            "revision_count": flow.state.revision_count,
            "message": (
                "Report generated. Review it and submit "
                "APPROVE or REVISE through /agent10/review."
            )
        }

    return {
        "status": flow.state.status,
        "topic": flow.state.topic,
        "audience": flow.state.audience,
        "revision_count": flow.state.revision_count,
        "report_file": flow.state.report_file
    }


# ============================================================
# 8. RESUME APPROVAL FLOW
# ============================================================

def review_approval_report(flow_id: str, feedback: str):

    if not flow_id or not flow_id.strip():
        raise ValueError("Flow ID cannot be empty.")

    if not feedback or not feedback.strip():
        raise ValueError("Review feedback cannot be empty.")

    flow = ApprovalReportFlow.from_pending(
        flow_id.strip()
    )

    result = flow.resume(feedback.strip())

    if isinstance(result, HumanFeedbackPending):

        return {
            "status": "pending_review",
            "flow_id": result.context.flow_id,
            "topic": flow.state.topic,
            "audience": flow.state.audience,
            "draft": result.context.method_output,
            "revision_count": flow.state.revision_count,
            "message": (
                "The report has been revised. Please review "
                "the new draft and submit your decision again."
            )
        }

    return {
        "status": flow.state.status,
        "topic": flow.state.topic,
        "audience": flow.state.audience,
        "revision_count": flow.state.revision_count,
        "report_file": flow.state.report_file,
        "message": (
            "Report approved and published."
            if flow.state.status == "approved"
            else "Flow completed."
        )
    }
'''
}

project_modules = {}

for project_number, source_code in PROJECT_SOURCES.items():
    module_name = f"_embedded_crewai_project_{project_number:02d}"
    module = types.ModuleType(module_name)
    module.__file__ = str(
        APP_DIR / "projects" / f"project_{project_number:02d}" / "main.py"
    )
    module.__package__ = ""
    sys.modules[module_name] = module
    exec(compile(source_code, module.__file__, "exec"), module.__dict__)
    project_modules[project_number] = module


app = FastAPI(title="CrewAI Agents API")


class Query(BaseModel):
    input: str


class ReviewQuery(BaseModel):
    flow_id: str
    feedback: str


def parse_input(value: str):
    """Parse JSON input when supplied; otherwise keep it as text."""
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return value


def get_object(value, required_fields):
    """Validate that input contains the required JSON fields."""
    data = parse_input(value)

    if not isinstance(data, dict):
        raise ValueError("Please provide a JSON object inside the input field.")

    missing = [field for field in required_fields if not data.get(field)]
    if missing:
        raise ValueError("Missing required fields: " + ", ".join(missing))

    return data


def make_response(result):
    return {"output": jsonable_encoder(result)}


@app.post("/agent1")
def agent1(q: Query):
    try:
        result = project_modules[1].run_blog_post(q.input)
        return make_response(result)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/agent2")
def agent2(q: Query):
    try:
        data = parse_input(q.input)

        if isinstance(data, dict):
            competitors = data.get("competitors")
        elif isinstance(data, list):
            competitors = data
        else:
            raise ValueError(
                'Send JSON containing "competitors" with exactly 3 URLs.'
            )

        if not isinstance(competitors, list) or len(competitors) != 3:
            raise ValueError("Please provide exactly 3 competitor URLs.")

        return make_response(
            project_modules[2].run_competitor_analysis(competitors)
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/agent3")
def agent3(q: Query):
    try:
        return make_response(project_modules[3].run_meeting_notes(q.input))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/agent4")
def agent4(q: Query):
    try:
        return make_response(project_modules[4].run_data_report(q.input))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/agent5")
def agent5(q: Query):
    try:
        data = parse_input(q.input)

        if isinstance(data, dict):
            result = project_modules[5].run_customer_support(
                ticket_id=data.get("ticket_id", "TICKET-101"),
                customer_name=data.get("customer_name", "Customer"),
                issue_description=data.get("issue_description", ""),
            )
        else:
            result = project_modules[5].run_customer_support(
                issue_description=data
            )

        return make_response(result)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/agent6")
def agent6(q: Query):
    try:
        data = get_object(
            q.input,
            ["job_title", "job_description", "resume_name", "resume_text"],
        )

        result = project_modules[6].run_resume_screening_text(
            data["job_title"],
            data["job_description"],
            data["resume_name"],
            data["resume_text"],
        )

        return make_response(result)

    except Exception as e:
        error_message = str(e)

        if "503" in error_message or "UNAVAILABLE" in error_message:
            raise HTTPException(
                status_code=503,
                detail=error_message
            )

        raise HTTPException(
            status_code=400,
            detail=error_message
        )

@app.post("/agent7")
def agent7(q: Query):
    try:
        data = get_object(q.input, ["issue_title", "issue_body"])
        result = project_modules[7].run_bug_triage(
            data["issue_title"],
            data["issue_body"],
        )
        return make_response(result)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/agent8")
def agent8(q: Query):
    try:
        return make_response(
            project_modules[8].run_content_repurposing(q.input)
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/agent9")
def agent9(q: Query):
    try:
        data = get_object(
            q.input,
            ["lead_name", "lead_company", "lead_website"],
        )
        result = project_modules[9].run_lead_qualification(
            data["lead_name"],
            data["lead_company"],
            data["lead_website"],
        )
        return make_response(result)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/agent10")
def agent10(q: Query):
    try:
        data = parse_input(q.input)

        if isinstance(data, dict):
            topic = data.get("topic", "")
            audience = data.get("audience", "General audience")
        else:
            topic = data
            audience = "General audience"

        if not isinstance(topic, str) or not topic.strip():
            raise ValueError("Please provide a report topic.")

        result = project_modules[10].run_approval_report(topic, audience)
        return make_response(result)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# Additional endpoint required to complete Project 10's human-review workflow.
@app.post("/agent10/review")
def agent10_review(q: ReviewQuery):
    try:
        result = project_modules[10].review_approval_report(
            q.flow_id,
            q.feedback,
        )
        return make_response(result)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/")
def home():
    return {"message": "CrewAI Agents API is running"}
