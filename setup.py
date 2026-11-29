import setuptools

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setuptools.setup(
    name="scraput",
    version="0.0.2",
    author="Vojtěch Semecký",
    author_email="vojtech@semecky.cz",
    description="Common utilities for scrapers and crawlers",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/vsemecky/scraput",
    py_modules=["scraput"],
    install_requires=[
        "beautifulsoup4",
        "numpy",
        "Pillow",
        "termcolor",
    ],
    python_requires=">=3.6",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ]
)