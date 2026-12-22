from setuptools import find_packages, setup

with open("README.md", "r", encoding="utf-8") as readme_file:
    long_description = readme_file.read()

setup(
    # Keep the original install name so existing `pip install ExpertOptionAPI`
    # workflows do not silently switch to an incompatible distribution.
    name="ExpertOptionAPI",
    version="0.8.0",
    description="Legacy ExpertOptionAPI compatibility namespace and signal-only analysis package",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(include=[
        "ExpertOptionAPI", "ExpertOptionAPI.*",
        "signal_assistant", "signal_assistant.*",
    ]),
    python_requires=">=3.10",
    install_requires=[],
    extras_require={
        # Google documents Interactions support from google-genai 2.3.0.
        "gemini": ["google-genai>=2.3.0,<4"],
        # Optional backend-only tick ingestion; never bundled into Android.
        "live-market-data": ["websockets>=14,<16"],
        "test": ["pytest>=8,<9"],
    },
    license="MIT",
)
