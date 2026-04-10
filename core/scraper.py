import pandas as pd
import time
import os
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException
from tabulate import tabulate

# ==============================
# LOAD ENV
# ==============================
load_dotenv()

EMAIL = os.getenv("LINKEDIN_EMAIL")
PASSWORD = os.getenv("LINKEDIN_PASSWORD")

# ==============================
# SETUP DRIVER
# ==============================
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")

browser = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options
)

wait = WebDriverWait(browser, 30)

# ==============================
# LOGIN
# ==============================
browser.get("https://www.linkedin.com/login")

try:
    wait.until(EC.presence_of_element_located((By.ID, "username"))).send_keys(EMAIL)
    browser.find_element(By.ID, "password").send_keys(PASSWORD)
    browser.find_element(By.XPATH, "//button[@type='submit']").click()

    wait.until(EC.url_contains("feed"))
    print("✅ Logged in successfully")

except:
    print("⚠️ Login manually")
    input("Press ENTER after login...")

# ==============================
# OPEN SEARCH PAGE
# ==============================
browser.get(
    "https://www.linkedin.com/jobs/search/?keywords=software%20engineer&location=India"
)
time.sleep(5)

print("📄 Current URL:", browser.current_url)

# ==============================
# SCROLL PAGE
# ==============================
for _ in range(25):
    browser.execute_script("window.scrollBy(0, 800)")
    time.sleep(1)

# ==============================
# GET JOB CARDS (FIXED)
# ==============================
JOB_CARD_XPATH = "//div[contains(@class,'job-card-container')]"

job_cards = browser.find_elements(By.XPATH, JOB_CARD_XPATH)

print("Jobs found:", len(job_cards))

# ==============================
# EXTRACT DATA
# ==============================
job_titles = []
companies = []
locations = []
descriptions = []
apply_links = []

for i in range(min(30, len(job_cards))):
    try:
        job_cards = browser.find_elements(By.XPATH, JOB_CARD_XPATH)
        job = job_cards[i]

        browser.execute_script("arguments[0].scrollIntoView();", job)
        time.sleep(1)

        browser.execute_script("arguments[0].click();", job)
        time.sleep(2)

        # TITLE
        title = job.find_element(
            By.XPATH, ".//a[contains(@class,'job-card-list__title')]"
        ).text

        # COMPANY
        company = job.find_element(
            By.XPATH, ".//div[contains(@class,'artdeco-entity-lockup__subtitle')]"
        ).text

        # ✅ FIXED LOCATION
        try:
            location_text = job.find_element(
                By.XPATH,
                ".//ul[contains(@class,'job-card-container__metadata-wrapper')]//li//span"
            ).text
        except:
            location_text = "N/A"

        # DESCRIPTION
        try:
            desc = browser.find_element(
                By.XPATH, "//div[contains(@class,'jobs-description__content')]"
            ).text.replace("\n", " ")[:500]
        except:
            desc = "N/A"

        # APPLY LINK
        try:
            apply_link = browser.find_element(
                By.XPATH, "//a[contains(@class,'jobs-apply-button')]"
            ).get_attribute("href")
        except:
            apply_link = browser.current_url

        print(f"{i+1}. {title} | {company} | {location_text}")

        job_titles.append(title)
        companies.append(company)
        locations.append(location_text)
        descriptions.append(desc)
        apply_links.append(apply_link)

    except StaleElementReferenceException:
        continue
    except Exception as e:
        print("Error:", e)
        continue
    
# ==============================
# SAVE DATA
# ==============================
df = pd.DataFrame({
    "Job Title": job_titles,
    "Company": companies,
    "Location": locations,
    "Description": descriptions,
    "Apply Link": apply_links,
})

print(tabulate(df, headers="keys", tablefmt="fancy_grid"))

df.to_csv("linkedin_jobs.csv", index=False)
print("✅ Saved to linkedin_jobs.csv")

# ==============================
# CLOSE
# ==============================
input("Press ENTER to close...")
browser.quit()