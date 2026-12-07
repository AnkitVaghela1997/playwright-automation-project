# Playwright Automation Project

This project demonstrates the use of the Playwright framework for automating tests on the demo website [The Internet](https://the-internet.herokuapp.com/). It follows the Page Object Model (POM) structure to organize the code effectively.

## Project Structure

```
playwright-automation-project
├── tests
│   ├── __init__.py
│   ├── conftest.py
│   └── test_the_internet.py
├── pages
│   ├── __init__.py
│   ├── base_page.py
│   ├── login_page.py
│   ├── dropdown_page.py
│   ├── dynamic_controls_page.py
│   ├── file_upload_page.py
│   ├── frames_page.py
│   ├── alerts_page.py
│   └── drag_and_drop_page.py
├── utils
│   ├── __init__.py
│   └── test_data.py
├── pytest.ini
├── requirements.txt
├── playwright.config.py
└── README.md
```

## Setup Instructions

1. **Clone the repository**:
   ```
   git clone <repository-url>
   cd playwright-automation-project
   ```

2. **Install dependencies**:
   Ensure you have Python installed, then run:
   ```
   pip install -r requirements.txt
   ```

3. **Run the tests**:
   Use pytest to run the tests:
   ```
   pytest
   ```

## Web Control App

Start the local automation control panel:

```bash
source .venv/bin/activate
python webapp/app.py
```

Open `http://127.0.0.1:5001`.

The control panel discovers pytest tests, creates and runs suites, stores HTML reports and JUnit results, and schedules suites using five-field cron expressions.

## Usage

- The tests are located in the `tests` directory and utilize the page objects defined in the `pages` directory.
- Each page object encapsulates the functionality of a specific page on the demo website, making it easy to maintain and extend the tests.

## Contributing

Feel free to submit issues or pull requests for improvements or additional features. 

## License

This project is licensed under the MIT License.