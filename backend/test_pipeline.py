
from pipeline import run_research_pipeline

topic = "AI agent safety and alignment risks in autonomous systems"

try:
    result = run_research_pipeline(topic)

    print("\nRESEARCH COMPLETED")
    print("\nTOPIC:", result["topic"])

    print("\nREPORT:\n")
    print(result["report"])

    print("\nCRITIQUE:\n")
    print(result["critique"])

    print("\nSOURCES:")
    for source in result["sources"]:
        print(source)

except Exception as e:
    print("\nRESEARCH FAILED:")
    print(e)
