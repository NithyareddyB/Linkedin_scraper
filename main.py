from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import time
import sqlite3
import pandas as pd

# 🔹 User input
company_name = input("Enter company name: ")
num_profiles = int(input("Enter number of profiles required: "))

roles = [
    "CEO",
    "CTO",
    "COO",
    "CFO",
    "VP",
    "Director",
    "Senior Manager"
]

# 🔹 SQLITE SETUP
conn = sqlite3.connect("linkedin_data.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    title TEXT,
    company TEXT,
    link TEXT UNIQUE
)
""")

conn.commit()

# ✅ CLEAR OLD DATA
cursor.execute("DELETE FROM profiles")
conn.commit()

# 🔹 Combine roles into one query
role_query = " OR ".join([f'"{role}"' for role in roles])
query = f'site:linkedin.com/in ({role_query}) "{company_name}"'

print("\nSearching for:", query)

# 🔹 Setup browser
options = webdriver.ChromeOptions()
options.add_argument("--disable-blink-features=AutomationControlled")
options.binary_location = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options
)

# 🔹 Open Google and search
driver.get("https://www.google.com")
time.sleep(2)

search_box = driver.find_element(By.NAME, "q")
search_box.send_keys(query)
search_box.send_keys(Keys.RETURN)

time.sleep(5)

# ✅ PAGINATION STARTS HERE
all_data = []

while len(all_data) < num_profiles:

    results = driver.find_elements(By.XPATH, "//a[h3]")

    for result in results:
        if len(all_data) >= num_profiles:
            break

        try:
            title_element = result.find_element(By.TAG_NAME, "h3")
            title_text = title_element.text
            link = result.get_attribute("href")

            if "linkedin.com/in" in link and title_text:

                parts = title_text.split(" - ")

                name = parts[0] if len(parts) > 0 else ""
                full_title = parts[1] if len(parts) > 1 else ""

                title = full_title
                company = ""

                # 🔹 Try splitting "at"
                if " at " in full_title.lower():
                    split_parts = full_title.split(" at ")
                    title = split_parts[0]
                    company = split_parts[1]
                    
                if name.strip() == "":
                    continue

                all_data.append({
                    "name": name.strip(),
                    "title": title.strip(),
                    "company": company.strip(),
                    "link": link
                })

        except:
            continue

    # 🔹 Go to next page
    try:
        next_button = driver.find_element(By.XPATH, "//a[@id='pnnext']")
        next_button.click()
        time.sleep(3)
    except:
        print("No more pages available")
        break

# 🔹 REMOVE DUPLICATES
unique_data = []
seen_links = set()

for person in all_data:
    if person["link"] not in seen_links:
        unique_data.append(person)
        seen_links.add(person["link"])

# 🔹 INSERT INTO DATABASE
for person in unique_data:
    try:
        cursor.execute("""
        INSERT INTO profiles (name, title, company, link)
        VALUES (?, ?, ?, ?)
        """, (
            person["name"],
            person["title"],
            person["company"],
            person["link"]
        ))
    except:
        continue

conn.commit()

# 🔹 PRINT CLEAN DATA
print("\nCleaned Data:\n")
for person in unique_data:
    print(person)

print("\nTotal unique profiles:", len(unique_data))

# 🔹 EXPORT TO EXCEL
cursor.execute("SELECT name, title, company, link FROM profiles")
rows = cursor.fetchall()

df = pd.DataFrame(rows, columns=["Name", "Title", "Company", "Link"])

# ✅ Make links clickable
df["Link"] = df["Link"].apply(lambda x: f'=HYPERLINK("{x}", "View Profile")')

file_name = f"{company_name}_linkedin_leads.xlsx"
df.to_excel(file_name, index=False)

print(f"\nExcel file created: {file_name}")

# 🔹 Close browser
input("\nPress Enter to close...")
driver.quit()

# 🔹 Close DB
conn.close()