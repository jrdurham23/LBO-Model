import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

previous_quarter = '2025-08-31'


class LBO():
    def __init__(self):
        self.ticker = yf.Ticker('ORCL')
        self.df = None

        self.working_capital = 100.0
        self.projected_years = 6
        self.total_months = self.projected_years * 12

    def get_data(self):
        ticker = self.ticker

        self.income = ticker.ttm_incomestmt[previous_quarter]
        self.balance = ticker.quarterly_balance_sheet[previous_quarter]
        self.cashflow = ticker.ttm_cashflow[previous_quarter]
        self.market = ticker.info
        
        self.market = pd.DataFrame.from_dict(self.market, orient='index', columns=['Financials'])
        self.market.index = self.market.index.str.title()


        self.balance = self.balance.to_frame(name='Financials')
        self.cashflow = self.cashflow.to_frame(name='Financials')
        self.income = self.income.to_frame(name='Financials')

        self.financials = pd.concat([self.market, self.balance, self.cashflow, self.income], verify_integrity=True)
        print(self.financials)
        self.financials.to_html('./financials.html')


        # Assumptions
        self.EBITDA = self.financials.loc['EBITDA', 'Financials']
        self.EV = self.financials.loc['Enterprisevalue', 'Financials']
        self.entry_multiple = self.EV / self.EBITDA
        self.y1_rev = self.financials.loc['Gross Profit', 'Financials']
        self.entry_cost = self.entry_multiple * self.EBITDA
        self.y1_rev_monthly = self.y1_rev / 12
        self.debt_ratio = self.financials.loc['Total Debt', 'Financials'] / self.financials.loc['Total Assets', 'Financials']
        self.equity_ratio = 1 - self.debt_ratio
        self.debt = self.debt_ratio * self.entry_cost
        self.equity = self.equity_ratio * self.entry_cost
        self.net_income = self.financials.loc['Net Income', 'Financials']
        self.rev_growth = self.financials.loc['Revenuegrowth', 'Financials']
        self.tax_rate = self.financials.loc['Tax Rate For Calcs', 'Financials']
        self.CapEx = self.financials.loc['Capital Expenditure', 'Financials']
        self.leverage_multiple = self.financials.loc['Net Debt', 'Financials'] / self.EBITDA
        self.EBITDA_margin = self.financials.loc['Ebitdamargins', 'Financials']
        self.DandA = self.financials.loc['Depreciation And Amortization', 'Financials']
        self.NWC_change = self.financials.loc['Change In Working Capital', 'Financials']
        
    def entry_valuation(self):
        self.purchase_value = self.EBITDA * self.entry_multiple
        self.inital_debt = self.purchase_value * self.debt_ratio
        self.debt_financing = self.leverage_multiple * self.EBITDA
        self.sponser_equity = self.purchase_value - self.debt_financing
        print('Entry', '\n', 'Purchase Value: ', self.purchase_value, '\n', 'Debt Financing: ', self.debt_financing, '\n', 'Sponser Equity: ', self.sponser_equity)
        

    def financial_forecast(self):
        self.revenue = self.y1_rev * (1 + self.rev_growth)
        self.EBITDA_forecast = self.EBITDA_margin * self.revenue
        self.interest_expense = self.debt_financing * 0.04
        print('Financial Forecast', '\n', 'Revenue: ', self.revenue, '\n', 'EBITDA: ', self.EBITDA_forecast, '\n', 'Interest Expense: ', self.interest_expense)


    def debt_schedule(self):
        self.FCF = (self.net_income + self.DandA) - (self.CapEx + self.NWC_change)
        print('FCF: ', self.FCF)

    def exit_valuation(self):
        self.TEV = self.EBITDA * self.entry_multiple
        self.cumulative_FCF = self.FCF * self.projected_years
        self.final_year_net_debt = self.debt_financing - self.cumulative_FCF
        self.exit_equity = self.TEV - self.final_year_net_debt
        self.MOIC = self.exit_equity / self.sponser_equity
        self.IRR = self.MOIC ** (1 / self.projected_years) - 1
        print('Exit', '\n', 'TEV: ', self.TEV, '\n', 'Final Year Net Debt: ', self.final_year_net_debt, '\n', 'Exit Equity: ', self.exit_equity, '\n', 'MOIC: ', self.MOIC, '\n', 'IRR: ', self.IRR)
    
    def create_projections(self):
        years = np.arange(0, self.projected_years + 1)
        
        self.revenue_proj = np.zeros(len(years))
        self.revenue_proj[0] = self.y1_rev
        for i in range(1, len(years)):
            self.revenue_proj[i] = self.revenue_proj[i-1] * (1 + self.rev_growth)
        
        self.ebitda_proj = self.revenue_proj * self.EBITDA_margin
        
        self.debt_balance = np.zeros(len(years))
        self.debt_balance[0] = self.debt_financing
        for i in range(1, len(years)):
            self.debt_balance[i] = max(0, self.debt_balance[i-1] - self.FCF)
        
        self.equity_value = np.zeros(len(years))
        self.equity_value[0] = self.sponser_equity
        for i in range(1, len(years)):
            total_enterprise_value = self.ebitda_proj[i] * self.entry_multiple
            self.equity_value[i] = total_enterprise_value - self.debt_balance[i]
        return years
    
    def plot_lbo_analysis(self):
        years = self.create_projections()
        
        # Create figure with subplots
        fig = plt.figure(figsize=(16, 10))
        fig.suptitle('LBO Analysis Dashboard - Oracle Corporation', fontsize=16, fontweight='bold')
        
        # 1. Revenue and EBITDA Growth
        ax1 = plt.subplot(2, 3, 1)
        ax1.plot(years, self.revenue_proj / 1e9, marker='o', linewidth=2, label='Revenue', color='#2E86AB')
        ax1.plot(years, self.ebitda_proj / 1e9, marker='s', linewidth=2, label='EBITDA', color='#A23B72')
        ax1.set_xlabel('Year', fontweight='bold')
        ax1.set_ylabel('USD (Billions)', fontweight='bold')
        ax1.set_title('Revenue & EBITDA Projection', fontweight='bold')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # 2. Debt Paydown Schedule
        ax2 = plt.subplot(2, 3, 2)
        ax2.fill_between(years, 0, self.debt_balance / 1e9, alpha=0.6, color='#F18F01')
        ax2.plot(years, self.debt_balance / 1e9, marker='o', linewidth=2, color='#C73E1D')
        ax2.set_xlabel('Year', fontweight='bold')
        ax2.set_ylabel('USD (Billions)', fontweight='bold')
        ax2.set_title('Debt Paydown Schedule', fontweight='bold')
        ax2.grid(True, alpha=0.3)
        
        # 3. Equity Value Buildup
        ax3 = plt.subplot(2, 3, 3)
        ax3.plot(years, self.equity_value / 1e9, marker='D', linewidth=3, color='#06A77D')
        ax3.fill_between(years, 0, self.equity_value / 1e9, alpha=0.3, color='#06A77D')
        ax3.set_xlabel('Year', fontweight='bold')
        ax3.set_ylabel('USD (Billions)', fontweight='bold')
        ax3.set_title('Equity Value Growth', fontweight='bold')
        ax3.grid(True, alpha=0.3)
        
        # 4. Capital Structure (Entry vs Exit)
        ax4 = plt.subplot(2, 3, 4)
        categories = ['Entry', 'Exit']
        debt_vals = [self.debt_financing / 1e9, self.final_year_net_debt / 1e9]
        equity_vals = [self.sponser_equity / 1e9, self.exit_equity / 1e9]
        
        x = np.arange(len(categories))
        width = 0.35
        
        ax4.bar(x, debt_vals, width, label='Debt', color='#F18F01')
        ax4.bar(x, equity_vals, width, bottom=debt_vals, label='Equity', color='#06A77D')
        ax4.set_ylabel('USD (Billions)', fontweight='bold')
        ax4.set_title('Capital Structure: Entry vs Exit', fontweight='bold')
        ax4.set_xticks(x)
        ax4.set_xticklabels(categories)
        ax4.legend()
        ax4.grid(True, alpha=0.3, axis='y')
        
        # 5. Returns Summary
        ax5 = plt.subplot(2, 3, 5)
        returns_data = {
            'MOIC': self.MOIC,
            'IRR': self.IRR * 100
        }
        colors = ['#2E86AB', '#A23B72']
        bars = ax5.bar(returns_data.keys(), returns_data.values(), color=colors, alpha=0.8)
        ax5.set_ylabel('Value', fontweight='bold')
        ax5.set_title('Investment Returns', fontweight='bold')
        ax5.grid(True, alpha=0.3, axis='y')
        
        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax5.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.2f}{"x" if bar.get_x() < 0.5 else "%"}',
                    ha='center', va='bottom', fontweight='bold')
        
        # 6. Key Metrics Summary Table
        ax6 = plt.subplot(2, 3, 6)
        ax6.axis('off')
        
        metrics_data = [
            ['Metric', 'Value'],
            ['Purchase Price', f'${self.purchase_value/1e9:.2f}B'],
            ['Entry Multiple', f'{self.entry_multiple:.2f}x'],
            ['Debt/Equity Ratio', f'{self.debt_ratio:.2%}/{self.equity_ratio:.2%}'],
            ['Revenue Growth', f'{self.rev_growth:.2%}'],
            ['EBITDA Margin', f'{self.EBITDA_margin:.2%}'],
            ['MOIC', f'{self.MOIC:.2f}x'],
            ['IRR', f'{self.IRR:.2%}'],
            ['Exit Equity Value', f'${self.exit_equity/1e9:.2f}B']
        ]
        
        table = ax6.table(cellText=metrics_data, cellLoc='left', loc='center',
                         colWidths=[0.5, 0.5])
        table.auto_set_font_size(False)
        table.set_fontsize(10)
        table.scale(1, 2)
        
        # Style header row
        for i in range(2):
            table[(0, i)].set_facecolor('#2E86AB')
            table[(0, i)].set_text_props(weight='bold', color='white')
        
        # Alternate row colors
        for i in range(1, len(metrics_data)):
            for j in range(2):
                if i % 2 == 0:
                    table[(i, j)].set_facecolor('#F0F0F0')
        
        ax6.set_title('Key Metrics Summary', fontweight='bold', pad=20)
        
        plt.tight_layout()
        plt.savefig('lbo_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
        
        print('\nPlot saved as "lbo_analysis.png"')


if __name__ == '__main__':
    lbo = LBO()
    lbo.get_data()
    lbo.entry_valuation()
    lbo.financial_forecast()
    lbo.debt_schedule()
    lbo.exit_valuation()
    lbo.plot_lbo_analysis()
