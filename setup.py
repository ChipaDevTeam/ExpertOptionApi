from setuptools import find_packages, setup

with open("README.md", "r", encoding="utf-8") as readme_file:
    long_description = readme_file.read()

setup(
    name="eo2-signal-assistant",
    version="0.1.0",
    description="Experimental signal-only market analysis helpers",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(include=["signal_assistant", "signal_assistant.*"]),
    python_requires=">=3.10",
    install_requires=[],
    extras_require={
        "gemini": ["google-genai>=1.55,<3"],
        "test": ["pytest>=8,<9"],
    },
    license="MIT",
)
