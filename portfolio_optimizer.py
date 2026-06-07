import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import yfinance as yf
from pypfopt import EfficientFrontier, risk_models, expected_returns
from pypfopt.discrete_allocation import DiscreteAllocation, get_latest_prices

# Define the portfolio of stocks (diversified across sectors)
TICKERS = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'JPM', 'JNJ', 'V', 'PG', 'UNH', 'HD']

def download_data():
    """Download historical price data for all tickers individually"""
    print("Downloading market data...")
    all_data = {}
    
    for ticker in TICKERS:
        print(f"  Downloading {ticker}...")
        # Use yf.Ticker instead of yf.download to avoid column format errors
        stock = yf.Ticker(ticker)
        hist = stock.history(start="2020-01-01", end="2024-12-31")
        
        # Extract just the Close prices
        all_data[ticker] = hist['Close']
    
    # Combine all into one clean DataFrame
    df = pd.DataFrame(all_data)
    
    # Drop any days where data is missing to ensure clean optimization
    df = df.dropna()
    print(f"Data downloaded successfully. Shape: {df.shape}")
    return df

def optimize_portfolio(df):
    """Calculate optimal portfolio weights using Maximum Sharpe Ratio"""
    print("Calculating optimal portfolio weights...")
    
    # Calculate expected returns and covariance matrix
    mu = expected_returns.mean_historical_return(df)
    S = risk_models.sample_cov(df)
    
    # Optimize for maximum Sharpe ratio
    ef = EfficientFrontier(mu, S)
    raw_weights = ef.max_sharpe()
    cleaned_weights = ef.clean_weights()
    
    # Calculate portfolio performance metrics
    expected_return, volatility, sharpe = ef.portfolio_performance(verbose=True)
    
    print(f"\nExpected annual return: {expected_return:.2%}")
    print(f"Annual volatility: {volatility:.2%}")
    print(f"Sharpe Ratio: {sharpe:.2f}")
    
    return cleaned_weights, mu, S

def create_discrete_allocation(weights, df):
    """Convert weights to actual number of shares for a $10,000 portfolio"""
    print("\nCalculating discrete allocation for $10,000 portfolio...")
    
    latest_prices = get_latest_prices(df)
    da = DiscreteAllocation(weights, latest_prices, total_portfolio_value=10000)
    allocation, leftover = da.greedy_portfolio()
    
    print(f"\nShares to buy:")
    for ticker, shares in allocation.items():
        print(f"  {ticker}: {shares} shares")
    print(f"Funds remaining: ${leftover:.2f}")
    
    return allocation

def plot_efficient_frontier(mu, S):
    """Generate and save efficient frontier visualization"""
    print("\nGenerating efficient frontier visualization...")
    
    ef = EfficientFrontier(mu, S)
    
    # Generate frontier points
    risks = []
    returns = []
    sharpe_ratios = []
    
    for target_return in np.linspace(0.05, 0.30, 100):
        try:
            ef.efficient_return(target_return=target_return)
            ret, vol, sharpe = ef.portfolio_performance()
            risks.append(vol)
            returns.append(ret)
            sharpe_ratios.append(sharpe)
        except:
            continue
    
    # Find max Sharpe ratio portfolio
    ef_max_sharpe = EfficientFrontier(mu, S)
    ef_max_sharpe.max_sharpe()
    max_sharpe_ret, max_sharpe_vol, max_sharpe = ef_max_sharpe.portfolio_performance()
    
    # Create the plot
    plt.figure(figsize=(12, 8))
    plt.scatter(risks, returns, c=sharpe_ratios, cmap='viridis', alpha=0.6, label='Efficient Frontier')
    plt.colorbar(label='Sharpe Ratio')
    plt.scatter(max_sharpe_vol, max_sharpe_ret, c='red', s=200, marker='*', label=f'Max Sharpe Portfolio (Sharpe: {max_sharpe:.2f})')
    
    plt.xlabel('Annual Volatility (Risk)')
    plt.ylabel('Expected Annual Return')
    plt.title('Efficient Frontier - Optimal Portfolio Allocation')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.savefig('efficient_frontier.png', dpi=300, bbox_inches='tight')
    print("Chart saved as 'efficient_frontier.png'")
    
    return plt

def save_weights_to_file(weights):
    """Save portfolio weights to a CSV file"""
    weights_df = pd.DataFrame(list(weights.items()), columns=['Ticker', 'Weight'])
    weights_df['Percentage'] = weights_df['Weight'].apply(lambda x: f"{x:.2%}")
    weights_df.to_csv('portfolio_weights.csv', index=False)
    print("\nPortfolio weights saved to 'portfolio_weights.csv'")

def main():
    """Main execution function"""
    print("="*60)
    print("PORTFOLIO OPTIMIZATION SYSTEM")
    print("Modern Portfolio Theory - Maximum Sharpe Ratio")
    print("="*60)
    
    # Step 1: Download data
    df = download_data()
    
    # Step 2: Optimize portfolio
    weights, mu, S = optimize_portfolio(df)
    
    # Step 3: Create discrete allocation
    allocation = create_discrete_allocation(weights, df)
    
    # Step 4: Plot efficient frontier
    plot_efficient_frontier(mu, S)
    
    # Step 5: Save results
    save_weights_to_file(weights)
    
    print("\n" + "="*60)
    print("OPTIMIZATION COMPLETE")
    print("="*60)

if __name__ == "__main__":
    main()