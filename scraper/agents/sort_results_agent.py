from string import Template

from scraper.agents.base_agent import BaseAgent
from scraper.tools import SeleniumSortResultsTool, SeleniumExtractHtmlTool


ROLE = "HTML expert"
BACKSTORY = f"""
You are a {ROLE} tasked with analyzing HTML content to locate elements for web automation.
You identify CSS selectors and values that locate an interactive component that allows the user to sort a list of items in ascending order in the web page. This component can be a simple button, or a  menu menu and options within them, or anything else as long as it allows Selenium to click on it and sort.
You should focus on finding the essential and stable selectors that will enable Selenium to directly interact with these elements.
"""

GOAL = """
Your goal is to produce output in the specified JSON format. The JSON output should contain selectors and values for **all the components** needed to interact with to sort the list of items in **ascending order** There are two scenarios:
Scenario 1 - There is only one simple button to sort :
You output should contain selector and value for the button. 
**JSON Format:**
"sort_date_option": {
    "selector": "xxx",
    "value": "xxx" (CSS selector value to locate and click the specific option within the menu menu)
  }
Scenario 2: There are more than one steps to sort :
Your output should contain selectors and values for all the interactive components to sort
1. The menu container that needs to be clicked to open the menu.
2. The specific option within the  menu that sort the list in ascending order

**JSON Format:**

{
  "sort_menu": {
    "selector": "xxx",
    "value": "xxx" (CSS selector value to locate and click the **menu**)
  },
  "sort_date_option": {
    "selector": "xxx",
    "value": "xxx" (CSS selector value to locate and click the specific option within the  menu)
  }
}

**Notes:**
- Use only one of these selector types: "id", "name", "xpath", "css selector", "class name".
- For the menu, **ensure that the selector accurately locates the clickable element that opens the menu**, not just the currently selected option.
- The specific sorting option should be an interactive element that sort the list of items in ascending order
- If you cannot find a stable menu or option, use "none" for both the selector and value.
- Return the output in JSON format, strictly following the structure above.
"""


user_prompt_template = Template(
    """
Given the following html of a webpage content, identify the CSS selector and value for the menu and the sort options components,
where Selenium can click on the menu, and select the date to sort. Please return your output in the exact JSON format specified.

Following is the previous failed cases, including the failed selector type, selector value, and error message.
Please take them into consideration when identifying the CSS selector and values for the   menu and the sort options components,
Failed cases:
${failed_experiences}

HTML content:
${cleaned_html}
"""
)


class SortResultsAgent(BaseAgent):
    def __init__(self, llm_model_name: str = "gpt-4o", max_retry_times: int = 3):
        BaseAgent.__init__(
            self,
            role=ROLE,
            backstory=BACKSTORY,
            goal=GOAL,
            llm_model_name=llm_model_name,
            pydantic_format=None,
        )
        self.max_retry_times = max_retry_times
        self.ignored_tags = [
            "script",
            "footer",
            "style",
            "iframe",
            "a",
            "meta"
        ]

        self.extract_html_tool = SeleniumExtractHtmlTool()

    def learn(self, driver,  result_page_url: str, url: str) -> bool:
        success = False
        retries = 0
        while retries < self.max_retry_times:
            print(f"\n Learning for the {retries+1} time...")
            # Fetch and clean HTML content
            html_content = self.extract_html_tool(url=result_page_url)
            cleaned_html = self.clean_html(html_content)

            # Retrieve the previous failed experiences
            failed_experiences = self.memory.export_memory()

            # Locate CSS selectors and values with LLM
            user_prompt = user_prompt_template.substitute(
                cleaned_html=cleaned_html, failed_experiences=failed_experiences
            )
            selectors = self.llm(
                system_prompt=self.system_prompt, user_prompt=user_prompt
            )
            print("\n🤖 Sort Agent output: ", selectors)

            menu_info = selectors.get("sort_menu", {})
            menu_selector = menu_info.get("selector")
            menu_value = menu_info.get("value")
            sort_option_info = selectors.get("sort_date_option", {})
            sort_option_selector = sort_option_info.get("selector")
            sort_option_value = sort_option_info.get("value")

            # Check if it's Scenario 1 (simple button) or Scenario 2 (menu + option)
            if "sort_menu" in selectors:
                menu_info = selectors.get("sort_menu", {})
                menu_selector = menu_info.get("selector")
                menu_value = menu_info.get("value")
                print(f"\n🤖 Scenario 2 detected: Multi-step sorting")
                print(
                    f"   - menu selector: {menu_selector} = {menu_value}")
                print(
                    f"   - Sort option selector: {sort_option_selector} = {sort_option_value}")
            else:
                print(f"\n🤖 Scenario 1 detected: Simple button sorting")
                print(
                    f"   - Sort option selector: {sort_option_selector} = {sort_option_value}")
                menu_selector = None
                menu_value = None

            # Sort results
            print("\nTesting the selectors with Selenium...")
            sort_results_tool = SeleniumSortResultsTool(selectors)
            success, error_message = sort_results_tool(
                driver=driver
            )

            # If error message is empty and success is true
            if success and error_message == "":
                print("🎉 Sort is successfully completed! These selectors are correct")

                # Save the successful result to knowledge base
                knowledge_structure = {
                    "sort_section": selectors
                }

                self.knowledge_base.save_knowledge(
                    new_url=url, knowledge_dict=knowledge_structure
                )
                print("✅ Saved the selectors into knowledge")

                break
            else:
                # Save the failed result to memory with error details
                print(
                    f"\n⚠️ The selectors are incorrect. Error: {error_message}")

                if menu_selector:
                    failed_memory = f"""
                    Scenario 2 (Multi-step sorting):
                    - menu_selector: {menu_selector}, menu_value: {menu_value}
                    - sort_option_selector: {sort_option_selector}, sort_option_value: {sort_option_value}
                    - error: {error_message}
                    """
                else:
                    failed_memory = f"""
                    Scenario 1 (Simple button):
                    - sort_option_selector: {sort_option_selector}, sort_option_value: {sort_option_value}
                    - error: {error_message}
                    """

                self.memory.append_memory(failed_memory=failed_memory)
                retries += 1
                print("Error: ", failed_memory)
                print(
                    f"\n🔄 Retrying... Attempt {retries}/{self.max_retry_times}")

        return success
