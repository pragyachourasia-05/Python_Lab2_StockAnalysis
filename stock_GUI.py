# Summary: This module contains the user interface and logic for a graphical user interface version of the stock manager program.

from datetime import datetime
from os import path
from tkinter import *
from tkinter import ttk
from tkinter import messagebox, simpledialog, filedialog
import csv
import stock_data
from stock_class import Stock, DailyData
from utilities import clear_screen, display_stock_chart, sortStocks, sortDailyData

class StockApp:
    def __init__(self):
        self.stock_list = []
        # check for database, create if not exists
        if path.exists("stocks.db") == False:
            stock_data.create_database()

        # Create Window
        self.root = Tk()
        self.root.title("Stock Manager")
        self.root.geometry("900x650")

        # Add Menubar
        self.menubar = Menu(self.root)

        # Add File Menu
        self.filemenu = Menu(self.menubar, tearoff=0)
        self.filemenu.add_command(label="Save Data", command=self.save)
        self.filemenu.add_command(label="Load Data", command=self.load)
        self.filemenu.add_separator()
        self.filemenu.add_command(label="Exit", command=self.root.quit)
        self.menubar.add_cascade(label="File", menu=self.filemenu)

        # Add Web Menu
        self.webmenu = Menu(self.menubar, tearoff=0)
        self.webmenu.add_command(label="Scrape Data from Yahoo! Finance...", command=self.scrape_web_data)
        self.webmenu.add_command(label="Import CSV From Yahoo! Finance...", command=self.importCSV_web_data)
        self.menubar.add_cascade(label="Web", menu=self.webmenu)

        # Add Chart Menu
        self.chartmenu = Menu(self.menubar, tearoff=0)
        self.chartmenu.add_command(label="Display Chart", command=self.display_chart)
        self.menubar.add_cascade(label="Chart", menu=self.chartmenu)

        # Add menus to window
        self.root.config(menu=self.menubar)

        # Add heading information
        self.headingLabel = Label(self.root, text="Stock Manager", font=("Arial", 16, "bold"))
        self.headingLabel.grid(row=0, column=0, columnspan=4, pady=5)

        # Stock list on the left
        stockListFrame = Frame(self.root)
        stockListFrame.grid(row=1, column=0, rowspan=6, padx=10, pady=5, sticky=N)

        Label(stockListFrame, text="Stocks", font=("Arial", 11, "bold")).pack()
        scrollbar = Scrollbar(stockListFrame, orient=VERTICAL)
        self.stockList = Listbox(stockListFrame, width=15, height=20, yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.stockList.yview)
        self.stockList.pack(side=LEFT)
        scrollbar.pack(side=RIGHT, fill=Y)
        self.stockList.bind("<<ListboxSelect>>", self.update_data)

        # Add Tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.grid(row=1, column=1, columnspan=3, rowspan=4, padx=10, pady=5, sticky=NSEW)

        # Set Up Main Tab
        self.mainTab = Frame(self.notebook)
        self.notebook.add(self.mainTab, text="Main")

        # Add Stock Section
        Label(self.mainTab, text="Add Stock", font=("Arial", 11, "bold")).grid(row=0, column=0, columnspan=2, pady=(10,2))
        Label(self.mainTab, text="Symbol:").grid(row=1, column=0, sticky=E, padx=5)
        self.addSymbolEntry = Entry(self.mainTab, width=10)
        self.addSymbolEntry.grid(row=1, column=1, sticky=W)

        Label(self.mainTab, text="Name:").grid(row=2, column=0, sticky=E, padx=5)
        self.addNameEntry = Entry(self.mainTab, width=25)
        self.addNameEntry.grid(row=2, column=1, sticky=W)

        Label(self.mainTab, text="Shares:").grid(row=3, column=0, sticky=E, padx=5)
        self.addSharesEntry = Entry(self.mainTab, width=10)
        self.addSharesEntry.grid(row=3, column=1, sticky=W)

        Button(self.mainTab, text="Add Stock", command=self.add_stock, bg="green", fg="white").grid(row=4, column=0, columnspan=2, pady=5)

        # Update/Delete Section
        Label(self.mainTab, text="Update / Delete Stock", font=("Arial", 11, "bold")).grid(row=5, column=0, columnspan=2, pady=(15,2))
        Label(self.mainTab, text="Shares:").grid(row=6, column=0, sticky=E, padx=5)
        self.updateSharesEntry = Entry(self.mainTab, width=10)
        self.updateSharesEntry.grid(row=6, column=1, sticky=W)

        Button(self.mainTab, text="Buy Shares", command=self.buy_shares, bg="blue", fg="white").grid(row=7, column=0, pady=5, padx=5)
        Button(self.mainTab, text="Sell Shares", command=self.sell_shares, bg="orange", fg="white").grid(row=7, column=1, pady=5, padx=5)
        Button(self.mainTab, text="Delete Stock", command=self.delete_stock, bg="red", fg="white").grid(row=8, column=0, columnspan=2, pady=5)

        # Setup History Tab
        self.historyTab = Frame(self.notebook)
        self.notebook.add(self.historyTab, text="History")

        Label(self.historyTab, text="Daily Price & Volume History", font=("Arial", 11, "bold")).pack(pady=5)
        histScrollbar = Scrollbar(self.historyTab)
        histScrollbar.pack(side=RIGHT, fill=Y)
        self.dailyDataList = Text(self.historyTab, width=50, height=20, yscrollcommand=histScrollbar.set)
        self.dailyDataList.pack()
        histScrollbar.config(command=self.dailyDataList.yview)

        # Setup Report Tab
        self.reportTab = Frame(self.notebook)
        self.notebook.add(self.reportTab, text="Report")

        Label(self.reportTab, text="Stock Report", font=("Arial", 11, "bold")).pack(pady=5)
        reportScrollbar = Scrollbar(self.reportTab)
        reportScrollbar.pack(side=RIGHT, fill=Y)
        self.stockReport = Text(self.reportTab, width=50, height=20, yscrollcommand=reportScrollbar.set)
        self.stockReport.pack()
        reportScrollbar.config(command=self.stockReport.yview)

        # Call MainLoop
        self.root.mainloop()

# This section provides the functionality

    # Load stocks and history from database.
    def load(self):
        self.stockList.delete(0, END)
        stock_data.load_stock_data(self.stock_list)
        sortStocks(self.stock_list)
        for stock in self.stock_list:
            self.stockList.insert(END, stock.symbol)
        messagebox.showinfo("Load Data", "Data Loaded")

    # Save stocks and history to database.
    def save(self):
        stock_data.save_stock_data(self.stock_list)
        messagebox.showinfo("Save Data", "Data Saved")

    # Refresh history and report tabs
    def update_data(self, evt):
        self.display_stock_data()

    # Display stock price and volume history.
    def display_stock_data(self):
        if not self.stockList.curselection():
            return
        symbol = self.stockList.get(self.stockList.curselection())
        for stock in self.stock_list:
            if stock.symbol == symbol:
                self.headingLabel['text'] = stock.name + " - " + str(stock.shares) + " Shares"
                self.dailyDataList.delete("1.0", END)
                self.stockReport.delete("1.0", END)

                # History tab
                self.dailyDataList.insert(END, "- Date -   - Price -   - Volume -\n")
                self.dailyDataList.insert(END, "=================================\n")
                for daily_data in stock.DataList:
                    row = daily_data.date.strftime("%m/%d/%y") + "   " + '${:0,.2f}'.format(daily_data.close) + "   " + str(daily_data.volume) + "\n"
                    self.dailyDataList.insert(END, row)

                # Report tab
                self.stockReport.insert(END, f"Report for: {stock.symbol} - {stock.name}\n")
                self.stockReport.insert(END, f"Shares: {stock.shares}\n")
                self.stockReport.insert(END, "=" * 35 + "\n")
                if len(stock.DataList) == 0:
                    self.stockReport.insert(END, "*** No daily history.\n")
                else:
                    latest = stock.DataList[-1]
                    oldest = stock.DataList[0]
                    high = max(stock.DataList, key=lambda d: d.close)
                    low = min(stock.DataList, key=lambda d: d.close)
                    gain_loss = (latest.close - oldest.close) * stock.shares
                    self.stockReport.insert(END, f"Latest Price:  ${latest.close:,.2f}  on {latest.date.strftime('%m/%d/%y')}\n")
                    self.stockReport.insert(END, f"Highest Price: ${high.close:,.2f}  on {high.date.strftime('%m/%d/%y')}\n")
                    self.stockReport.insert(END, f"Lowest Price:  ${low.close:,.2f}  on {low.date.strftime('%m/%d/%y')}\n")
                    self.stockReport.insert(END, f"Gain/Loss:     ${gain_loss:,.2f}\n")

    # Add new stock to track.
    def add_stock(self):
        if self.addSymbolEntry.get() == "" or self.addNameEntry.get() == "" or self.addSharesEntry.get() == "":
            messagebox.showerror("Error", "Please fill in all fields.")
            return
        new_stock = Stock(self.addSymbolEntry.get().upper(), self.addNameEntry.get(), float(str(self.addSharesEntry.get())))
        self.stock_list.append(new_stock)
        self.stockList.insert(END, self.addSymbolEntry.get().upper())
        self.addSymbolEntry.delete(0, END)
        self.addNameEntry.delete(0, END)
        self.addSharesEntry.delete(0, END)
        messagebox.showinfo("Add Stock", "Stock Added Successfully")

    # Buy shares of stock.
    def buy_shares(self):
        if not self.stockList.curselection():
            messagebox.showerror("Error", "Please select a stock first.")
            return
        symbol = self.stockList.get(self.stockList.curselection())
        for stock in self.stock_list:
            if stock.symbol == symbol:
                stock.buy(float(self.updateSharesEntry.get()))
                self.headingLabel['text'] = stock.name + " - " + str(stock.shares) + " Shares"
        messagebox.showinfo("Buy Shares", "Shares Purchased")
        self.updateSharesEntry.delete(0, END)

    # Sell shares of stock.
    def sell_shares(self):
        if not self.stockList.curselection():
            messagebox.showerror("Error", "Please select a stock first.")
            return
        symbol = self.stockList.get(self.stockList.curselection())
        for stock in self.stock_list:
            if stock.symbol == symbol:
                stock.sell(float(self.updateSharesEntry.get()))
                self.headingLabel['text'] = stock.name + " - " + str(stock.shares) + " Shares"
        messagebox.showinfo("Sell Shares", "Shares Sold")
        self.updateSharesEntry.delete(0, END)

    # Remove stock and all history from being tracked.
    def delete_stock(self):
        if not self.stockList.curselection():
            messagebox.showerror("Error", "Please select a stock first.")
            return
        symbol = self.stockList.get(self.stockList.curselection())
        confirm = messagebox.askyesno("Delete Stock", "Are you sure you want to delete " + symbol + "?")
        if confirm:
            for stock in self.stock_list:
                if stock.symbol == symbol:
                    self.stock_list.remove(stock)
                    break
            # Remove from listbox
            selected_index = self.stockList.curselection()
            self.stockList.delete(selected_index)
            self.headingLabel['text'] = "Stock Manager"
            self.dailyDataList.delete("1.0", END)
            self.stockReport.delete("1.0", END)
            messagebox.showinfo("Delete Stock", symbol + " deleted.")

    # Get data from web scraping.
    def scrape_web_data(self):
        if not self.stockList.curselection():
            messagebox.showerror("Error", "Please select a stock first.")
            return
        dateFrom = simpledialog.askstring("Starting Date", "Enter Starting Date (m/d/yy)")
        dateTo = simpledialog.askstring("Ending Date", "Enter Ending Date (m/d/yy)")
        if dateFrom is None or dateTo is None:
            return
        try:
            stock_data.retrieve_stock_web(dateFrom, dateTo, self.stock_list)
        except:
            messagebox.showerror("Cannot Get Data from Web", "Check Path for Chrome Driver")
            return
        self.display_stock_data()
        messagebox.showinfo("Get Data From Web", "Data Retrieved")

    # Import CSV stock history file.
    def importCSV_web_data(self):
        if not self.stockList.curselection():
            messagebox.showerror("Error", "Please select a stock first.")
            return
        symbol = self.stockList.get(self.stockList.curselection())
        filename = filedialog.askopenfilename(title="Select " + symbol + " File to Import", filetypes=[('Yahoo Finance! CSV', '*.csv')])
        if filename != "":
            stock_data.import_stock_web_csv(self.stock_list, symbol, filename)
            self.display_stock_data()
            messagebox.showinfo("Import Complete", symbol + " Import Complete")

    # Display stock price chart.
    def display_chart(self):
        if not self.stockList.curselection():
            messagebox.showerror("Error", "Please select a stock first.")
            return
        symbol = self.stockList.get(self.stockList.curselection())
        display_stock_chart(self.stock_list, symbol)


def main():
    app = StockApp()


if __name__ == "__main__":
    # execute only if run as a script
    main()
