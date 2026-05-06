# Summary: This module contains the functions used by both console and GUI programs to manage stock data.

import sqlite3
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import time
import csv
from datetime import datetime
from utilities import clear_screen
from utilities import sortDailyData
from stock_class import Stock, DailyData

# Create the SQLite database
def create_database():
    stockDB = "stocks.db"
    conn = sqlite3.connect(stockDB)
    cur = conn.cursor()
    createStockTableCmd = """CREATE TABLE IF NOT EXISTS stocks (
                            symbol TEXT NOT NULL PRIMARY KEY,
                            name TEXT,
                            shares REAL
                        );"""
    createDailyDataTableCmd = """CREATE TABLE IF NOT EXISTS dailyData (
                                symbol TEXT NOT NULL,
                                date TEXT NOT NULL,
                                price REAL NOT NULL,
                                volume REAL NOT NULL,
                                PRIMARY KEY (symbol, date)
                        );"""
    cur.execute(createStockTableCmd)
    cur.execute(createDailyDataTableCmd)
    conn.commit()
    conn.close()

# Save stocks and daily data into database
def save_stock_data(stock_list):
    stockDB = "stocks.db"
    conn = sqlite3.connect(stockDB)
    cur = conn.cursor()
    insertStockCmd = """INSERT INTO stocks
                            (symbol, name, shares)
                            VALUES
                            (?, ?, ?); """
    insertDailyDataCmd = """INSERT INTO dailyData
                                    (symbol, date, price, volume)
                                    VALUES
                                    (?, ?, ?, ?);"""
    for stock in stock_list:
        insertValues = (stock.symbol, stock.name, stock.shares)
        try:
            cur.execute(insertStockCmd, insertValues)
            conn.commit()
        except:
            pass
        for daily_data in stock.DataList:
            insertValues = (stock.symbol, daily_data.date.strftime("%m/%d/%y"), daily_data.close, daily_data.volume)
            try:
                cur.execute(insertDailyDataCmd, insertValues)
                conn.commit()
            except:
                pass
    conn.close()

# Load stocks and daily data from database
def load_stock_data(stock_list):
    stock_list.clear()
    stockDB = "stocks.db"
    conn = sqlite3.connect(stockDB)
    stockCur = conn.cursor()
    stockSelectCmd = """SELECT symbol, name, shares FROM stocks; """
    stockCur.execute(stockSelectCmd)
    stockRows = stockCur.fetchall()
    for row in stockRows:
        new_stock = Stock(row[0], row[1], row[2])
        dailyDataCur = conn.cursor()
        dailyDataCmd = """SELECT date, price, volume FROM dailyData WHERE symbol=?; """
        selectValue = (new_stock.symbol)
        dailyDataCur.execute(dailyDataCmd, (selectValue,))
        dailyDataRows = dailyDataCur.fetchall()
        for dailyRow in dailyDataRows:
            daily_data = DailyData(datetime.strptime(dailyRow[0], "%m/%d/%y"), float(dailyRow[1]), float(dailyRow[2]))
            new_stock.add_data(daily_data)
        stock_list.append(new_stock)
    conn.close()
    sortDailyData(stock_list)

# Get stock price history from Yahoo Finance using Selenium + BeautifulSoup
def retrieve_stock_web(dateStart, dateEnd, stock_list):
    # Convert input dates (m/d/yy) to Unix timestamps for Yahoo Finance URL
    dateFrom = str(int(time.mktime(time.strptime(dateStart, "%m/%d/%y"))))
    dateTo = str(int(time.mktime(time.strptime(dateEnd, "%m/%d/%y"))))
    recordCount = 0

    for stock in stock_list:
        stockSymbol = stock.symbol

        # Build Yahoo Finance URL
        url = ("https://finance.yahoo.com/quote/" + stockSymbol +
               "/history/?period1=" + dateFrom +
               "&period2=" + dateTo)

        # Set up Chrome options - remove headless so browser opens visibly
        options = webdriver.ChromeOptions()
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36")
        options.add_experimental_option('excludeSwitches', ['enable-logging'])

        try:
            driver = webdriver.Chrome(options=options)

            # Hide webdriver flag so Yahoo Finance doesnt block us
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

            driver.get(url)

            # Wait up to 20 seconds for page to load
            time.sleep(8)

            # Scroll down to load more data
            driver.execute_script("window.scrollTo(0, 500);")
            time.sleep(3)

        except Exception as e:
            raise RuntimeWarning("Chrome Driver Not Found: " + str(e))

        # Get page source and parse with BeautifulSoup
        soup = BeautifulSoup(driver.page_source, "html.parser")
        driver.quit()

        # Try multiple ways to find the data table
        # Method 1 - look for table tag
        table = soup.find("table")

        if table:
            dataRows = table.find_all("tr")
            for row in dataRows:
                td = row.find_all("td")
                rowList = [i.text.strip() for i in td]
                if len(rowList) == 7:
                    try:
                        date = datetime.strptime(rowList[0], "%b %d, %Y")
                        close = float(rowList[4].replace(',', ''))
                        volume = float(rowList[6].replace(',', ''))
                        daily_data = DailyData(date, close, volume)
                        stock.add_data(daily_data)
                        recordCount += 1
                    except:
                        pass

        # Method 2 - if table not found, look for data in divs
        if recordCount == 0:
            rows = soup.find_all("tr", {"class": lambda x: x and "row" in x.lower()})
            for row in rows:
                td = row.find_all("td")
                rowList = [i.text.strip() for i in td]
                if len(rowList) >= 6:
                    try:
                        date = datetime.strptime(rowList[0], "%b %d, %Y")
                        close = float(rowList[4].replace(',', ''))
                        volume = float(rowList[6].replace(',', ''))
                        daily_data = DailyData(date, close, volume)
                        stock.add_data(daily_data)
                        recordCount += 1
                    except:
                        pass

    sortDailyData(stock_list)
    return recordCount

# Get price and volume history from Yahoo! Finance using CSV import.
def import_stock_web_csv(stock_list, symbol, filename):
    for stock in stock_list:
        if stock.symbol == symbol:
            with open(filename, newline='') as stockdata:
                datareader = csv.reader(stockdata, delimiter=',')
                next(datareader)  # skip header row
                for row in datareader:
                    try:
                        daily_data = DailyData(
                            datetime.strptime(row[0], "%Y-%m-%d"),
                            float(row[4]),   # Close price
                            float(row[6])    # Volume
                        )
                        stock.add_data(daily_data)
                    except:
                        pass
            sortDailyData(stock_list)
            return

def main():
    clear_screen()
    print("This module will handle data storage and retrieval.")

if __name__ == "__main__":
    main()
