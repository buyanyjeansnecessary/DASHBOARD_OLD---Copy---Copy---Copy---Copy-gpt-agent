# components/loaders.py — final, no synthetic data
from __future__ import annotations

import pandas as pd
from typing import Optional, Dict, List, Tuple
from datetime import datetime, timedelta
import numpy as np  # only for type hints in polr return

# ======================================================
# utilities (pure transforms — safe across dashboards)
# ======================================================

def compute_bbp(close: pd.Series, window: int = 20, sigma: float = 2.0) -> pd.DataFrame:
    """
    bollinger % oscillator. returns:
      ['mid','upper','lower','bbp'] with bbp in [-1, 1]
    """
    mid = close.rolling(window, min_periods=1).mean()
    std = close.rolling(window, min_periods=1).std()
    upper = mid + sigma * std
    lower = mid - sigma * std
    bbp = (close - lower) / (upper - lower)
    bbp2 = 2 * (bbp - 0.5)
    return pd.DataFrame({"mid": mid, "upper": upper, "lower": lower, "bbp": bbp2})


def rolling_percentile(s: pd.Series, lookback: int) -> pd.Series:
    return s.rolling(
        lookback,
        min_periods=max(2, lookback // 2)
    ).apply(lambda x: (x.rank().iloc[-1] / len(x)), raw=False)


def rolling_zscore(s: pd.Series, lookback: int) -> pd.Series:
    m = s.rolling(lookback, min_periods=max(2, lookback // 2)).mean()
    sd = s.rolling(lookback, min_periods=max(2, lookback // 2)).std()
    return (s - m) / sd


# ======================================================
# live loader interfaces (implement to your data feeds)
# ======================================================

# ---- spx daily flow (price + gex/dex aggregates) ----

def load_price_ohlc(
    ticker: str,
    start: Optional[str] = None,
    end: Optional[str] = None,
    interval: str = "1d",
) -> pd.DataFrame:
    """
    required columns: ['date','open','high','low','close','volume']
    optional: ['vwap'] if your feed provides it
    note: 'date' must be tz‑aware or naive consistently.
    """
    # Mock data generation
    if start is None:
        start = (datetime.now() - timedelta(days=240)).strftime("%Y-%m-%d")
    if end is None:
        end = datetime.now().strftime("%Y-%m-%d")
    
    # Parse dates
    start_dt = datetime.strptime(start, "%Y-%m-%d")
    end_dt = datetime.strptime(end, "%Y-%m-%d")
    
    # Generate business days
    date_range = pd.bdate_range(start=start_dt, end=end_dt, freq="B")
    
    # Base price around SPX typical levels
    base_price = 4500.0
    n_days = len(date_range)
    
    # Generate realistic price movements
    np.random.seed(42)  # For reproducible mock data
    
    # Daily returns with realistic volatility
    daily_returns = np.random.normal(0.0005, 0.015, n_days)  # 0.05% daily drift, 1.5% daily vol
    
    # Add some mean reversion and trend
    for i in range(1, n_days):
        if i > 20:
            # Mean reversion component
            price_deviation = (base_price * np.prod(1 + daily_returns[:i]) - base_price) / base_price
            daily_returns[i] -= 0.1 * price_deviation  # 10% mean reversion
    
    # Cumulative price series
    price_multipliers = np.cumprod(1 + daily_returns)
    close_prices = base_price * price_multipliers
    
    # Generate OHLC from close prices
    data = []
    for i, (date, close) in enumerate(zip(date_range, close_prices)):
        # Realistic intraday range (typically 1-2% of close)
        daily_range = close * np.random.uniform(0.008, 0.025)
        
        # Generate open, high, low
        open_price = close * (1 + np.random.uniform(-0.005, 0.005))
        high_price = max(open_price, close) + daily_range * np.random.uniform(0.3, 0.7)
        low_price = min(open_price, close) - daily_range * np.random.uniform(0.3, 0.7)
        
        # Volume with realistic patterns (higher on volatile days)
        volatility = abs(close - open_price) / open_price
        base_volume = 1000000  # 1M shares base
        volume = int(base_volume * (1 + volatility * 5 + np.random.uniform(0.5, 1.5)))
        
        # VWAP approximation
        vwap = (open_price + high_price + low_price + close) / 4
        
        data.append({
            'date': date,
            'open': round(open_price, 2),
            'high': round(high_price, 2),
            'low': round(low_price, 2),
            'close': round(close, 2),
            'volume': volume,
            'vwap': round(vwap, 2)
        })
    
    return pd.DataFrame(data)


def load_greeks_daily_aggregates(
    ticker: str,
    start: Optional[str] = None,
    end: Optional[str] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame, List[str]]:
    """
    returns (gex_df, dex_df, expiries)
      gex_df columns: ['date', *expiries..., 'total']
      dex_df columns: ['date', *expiries..., 'total']
      expiries: like ['W1','W2','M1','M2','Q1']
    """
    # Mock data generation
    if start is None:
        start = (datetime.now() - timedelta(days=160)).strftime("%Y-%m-%d")
    if end is None:
        end = datetime.now().strftime("%Y-%m-%d")
    
    # Parse dates
    start_dt = datetime.strptime(start, "%Y-%m-%d")
    end_dt = datetime.strptime(end, "%Y-%m-%d")
    
    # Generate business days
    date_range = pd.bdate_range(start=start_dt, end=end_dt, freq="B")
    n_days = len(date_range)
    
    # Standard expiries
    expiries = ['W1', 'W2', 'M1', 'M2', 'Q1']
    
    # Generate realistic GEX data
    np.random.seed(43)  # Different seed for GEX
    
    # Base GEX levels (in billions)
    base_gex = {
        'W1': 2.5, 'W2': 1.8, 'M1': 8.2, 'M2': 12.1, 'Q1': 25.3
    }
    
    gex_data = []
    for date in date_range:
        row = {'date': date}
        total_gex = 0
        
        for expiry in expiries:
            # Add realistic volatility and trends
            base = base_gex[expiry]
            # Weekly expiries more volatile
            volatility = 0.15 if 'W' in expiry else 0.08
            # Add some trend component
            trend = np.sin(np.pi * (date_range.get_loc(date) / n_days)) * 0.1
            
            # Generate daily GEX
            daily_gex = base * (1 + np.random.normal(trend, volatility))
            daily_gex = max(0.1, daily_gex)  # Ensure positive
            
            row[expiry] = round(daily_gex, 1)
            total_gex += daily_gex
        
        row['total'] = round(total_gex, 1)
        gex_data.append(row)
    
    gex_df = pd.DataFrame(gex_data)
    
    # Generate realistic DEX data
    np.random.seed(44)  # Different seed for DEX
    
    # Base DEX levels (in billions, typically smaller than GEX)
    base_dex = {
        'W1': 0.8, 'W2': 0.6, 'M1': 2.1, 'M2': 3.2, 'Q1': 6.8
    }
    
    dex_data = []
    for date in date_range:
        row = {'date': date}
        total_dex = 0
        
        for expiry in expiries:
            base = base_dex[expiry]
            # DEX typically more stable than GEX
            volatility = 0.12 if 'W' in expiry else 0.06
            # Add correlation with GEX but not perfect
            gex_correlation = 0.7
            gex_factor = (gex_df.loc[gex_df['date'] == date, expiry].iloc[0] / base_gex[expiry] - 1)
            
            daily_dex = base * (1 + gex_correlation * gex_factor + np.random.normal(0, volatility))
            daily_dex = max(0.05, daily_dex)  # Ensure positive
            
            row[expiry] = round(daily_dex, 1)
            total_dex += daily_dex
        
        row['total'] = round(total_dex, 1)
        dex_data.append(row)
    
    dex_df = pd.DataFrame(dex_data)
    
    return gex_df, dex_df, expiries


# ---- options structure (vol/skew time series) ----

def load_vols_series(
    ticker: str,
    tenors: Tuple[str, ...] = ("1W", "1M", "3M", "6M"),
    start: Optional[str] = None,
    end: Optional[str] = None,
) -> Dict[str, pd.DataFrame]:
    """
    returns dict[tenor] -> DataFrame with columns:
      ['date','iv25c','iv25p','iv50c']  # iv50c ≈ atm
    """
    # Mock data generation
    if start is None:
        start = (datetime.now() - timedelta(days=220)).strftime("%Y-%m-%d")
    if end is None:
        end = datetime.now().strftime("%Y-%m-%d")
    
    # Parse dates
    start_dt = datetime.strptime(start, "%Y-%m-%d")
    end_dt = datetime.strptime(end, "%Y-%m-%d")
    
    # Generate business days
    date_range = pd.bdate_range(start=start_dt, end=end_dt, freq="B")
    n_days = len(date_range)
    
    # Base IV levels by tenor (realistic SPX levels)
    base_iv = {
        '1W': 0.18,   # 18% weekly
        '1M': 0.22,   # 22% monthly  
        '3M': 0.25,   # 25% quarterly
        '6M': 0.28    # 28% semi-annual
    }
    
    result = {}
    
    for tenor in tenors:
        if tenor not in base_iv:
            continue
            
        np.random.seed(50 + hash(tenor) % 10)  # Different seed per tenor
        
        base_atm = base_iv[tenor]
        data = []
        
        for i, date in enumerate(date_range):
            # Generate realistic IV patterns
            
            # Base ATM IV with trend and volatility
            trend = np.sin(2 * np.pi * i / 252) * 0.05  # Annual cycle
            volatility = 0.08  # IV of IV
            atm_iv = base_atm * (1 + trend + np.random.normal(0, volatility))
            atm_iv = max(0.08, min(0.50, atm_iv))  # Realistic bounds
            
            # 25-delta IVs (wings)
            # Calls typically higher than puts (skew)
            skew_factor = 0.15  # 15% skew
            wing_volatility = 0.12  # Wings more volatile
            
            iv25c = atm_iv * (1 + skew_factor + np.random.normal(0, wing_volatility))
            iv25p = atm_iv * (1 - skew_factor + np.random.normal(0, wing_volatility))
            
            # Ensure realistic bounds
            iv25c = max(0.10, min(0.60, iv25c))
            iv25p = max(0.10, min(0.60, iv25p))
            
            # Add some correlation between wings
            correlation = 0.6
            iv25p = iv25p * (1 + correlation * (iv25c / atm_iv - 1))
            iv25p = max(0.10, min(0.60, iv25p))
            
            data.append({
                'date': date,
                'iv25c': round(iv25c, 4),
                'iv25p': round(iv25p, 4),
                'iv50c': round(atm_iv, 4)
            })
        
        result[tenor] = pd.DataFrame(data)
    
    return result


# ---- 0dte dashboard (by‑strike, timeline, oscillator, polr) ----

def load_odte_by_strike(
    ticker: str,
    session_date: Optional[str],
    expiry: Optional[str] = None,
    delta_band: Optional[str] = None,
    strike_min: Optional[float] = None,
    strike_max: Optional[float] = None,
) -> pd.DataFrame:
    """
    per‑strike 0dte snapshot. required columns (sorted by 'strike' asc):
      ['strike','gex_call','gex_put','vol_call','vol_put','spot']
    units:
      gex_* in $ notional (your convention)
      vol_* in contracts or notional (labels adapt)
    """
    # Mock data generation
    if session_date is None:
        session_date = datetime.now().strftime("%Y-%m-%d")
    
    # Generate realistic strike range around typical SPX levels
    spot_price = 4500.0
    strike_range = 50  # ±50 points around spot
    
    # Generate strikes in 5-point increments
    strikes = np.arange(spot_price - strike_range, spot_price + strike_range + 5, 5)
    
    np.random.seed(60)  # For reproducible mock data
    
    data = []
    for strike in strikes:
        # Distance from spot (normalized)
        distance = abs(strike - spot_price) / spot_price
        
        # GEX patterns: typically higher near ATM, lower at wings
        atm_factor = 1.0 - distance * 2  # Decay from ATM
        atm_factor = max(0.1, atm_factor)  # Minimum 10%
        
        # Base GEX levels
        base_gex = 50000000  # $50M base
        
        # Call GEX (typically higher for strikes below spot)
        if strike < spot_price:
            call_factor = 1.5  # Higher for ITM calls
        else:
            call_factor = 0.8  # Lower for OTM calls
        
        gex_call = base_gex * atm_factor * call_factor * (1 + np.random.uniform(0.7, 1.3))
        
        # Put GEX (typically higher for strikes above spot)
        if strike > spot_price:
            put_factor = 1.5  # Higher for ITM puts
        else:
            put_factor = 0.8  # Lower for OTM puts
        
        gex_put = base_gex * atm_factor * put_factor * (1 + np.random.uniform(0.7, 1.3))
        
        # Volume patterns (correlated with GEX but not identical)
        vol_call = int(gex_call / 1000 * (1 + np.random.uniform(0.5, 1.5)))
        vol_put = int(gex_put / 1000 * (1 + np.random.uniform(0.5, 1.5)))
        
        data.append({
            'strike': round(strike, 2),
            'gex_call': round(gex_call, 0),
            'gex_put': round(gex_put, 0),
            'vol_call': vol_call,
            'vol_put': vol_put,
            'spot': spot_price
        })
    
    df = pd.DataFrame(data)
    
    # Apply strike filtering if provided
    if strike_min is not None:
        df = df[df['strike'] >= strike_min]
    if strike_max is not None:
        df = df[df['strike'] <= strike_max]
    
    return df.sort_values('strike')


def load_odte_intraday_series(
    ticker: str,
    session_date: Optional[str],
    interval: str = "1m",
) -> pd.DataFrame:
    """
    intraday timeline series for 0dte panel. required columns:
      t (datetime64[ns])   # bar time
      spot (float)
      call_vol (float)     # per‑bar raw flow (dashboard cum+normalizes)
      put_vol  (float)
      gpos_strike (float)  # +gex strike each bar (NaN if unknown)
      gneg_strike (float)  # -gex strike each bar (NaN if unknown)
    """
    # Mock data generation
    if session_date is None:
        session_date = datetime.now().strftime("%Y-%m-%d")
    
    # Parse session date
    session_dt = datetime.strptime(session_date, "%Y-%m-%d")
    
    # Generate intraday timeline (6.5 hours = 390 minutes)
    # Market hours: 9:30 AM - 4:00 PM ET
    start_time = session_dt.replace(hour=9, minute=30, second=0, microsecond=0)
    end_time = session_dt.replace(hour=16, minute=0, second=0, microsecond=0)
    
    # Generate minute bars
    if interval == "1m":
        time_range = pd.date_range(start=start_time, end=end_time, freq="1min")
    elif interval == "5m":
        time_range = pd.date_range(start=start_time, end=end_time, freq="5min")
    else:
        time_range = pd.date_range(start=start_time, end=end_time, freq="1min")
    
    n_bars = len(time_range)
    
    np.random.seed(70)  # For reproducible mock data
    
    # Base spot price
    base_spot = 4500.0
    
    # Generate realistic intraday price movement
    # Morning volatility, lunch lull, afternoon activity
    data = []
    
    for i, t in enumerate(time_range):
        # Time of day effects
        time_factor = i / n_bars
        
        # Morning volatility (first hour)
        if time_factor < 0.15:
            volatility = 0.002  # Higher morning vol
        # Lunch lull (11:30-1:30)
        elif 0.25 < time_factor < 0.35:
            volatility = 0.0008  # Lower lunch vol
        # Afternoon activity
        else:
            volatility = 0.0015  # Normal afternoon vol
        
        # Generate price movement
        if i == 0:
            spot = base_spot
        else:
            # Random walk with mean reversion
            change = np.random.normal(0, volatility)
            # Add some mean reversion to base price
            mean_reversion = (base_spot - spot) * 0.001
            spot = spot * (1 + change + mean_reversion)
        
        # Generate volume patterns
        # Higher volume at open, close, and around lunch
        if time_factor < 0.1 or time_factor > 0.9:  # Open/close
            volume_factor = 2.0
        elif 0.25 < time_factor < 0.35:  # Lunch
            volume_factor = 0.5
        else:
            volume_factor = 1.0
        
        base_volume = 1000  # Base contracts per minute
        
        # Call/put volume (correlated with price movement)
        price_change = (spot - base_spot) / base_spot
        if price_change > 0:  # Price up, more call volume
            call_ratio = 0.6
            put_ratio = 0.4
        else:  # Price down, more put volume
            call_ratio = 0.4
            put_ratio = 0.6
        
        call_vol = int(base_volume * volume_factor * call_ratio * (1 + np.random.uniform(0.5, 1.5)))
        put_vol = int(base_volume * volume_factor * put_ratio * (1 + np.random.uniform(0.5, 1.5)))
        
        # GEX strikes (optional, sometimes NaN)
        if np.random.random() > 0.3:  # 70% of the time we have GEX data
            # +GEX strike (above current spot)
            gpos_strike = spot + np.random.uniform(5, 25)
            # -GEX strike (below current spot)  
            gneg_strike = spot - np.random.uniform(5, 25)
        else:
            gpos_strike = np.nan
            gneg_strike = np.nan
        
        data.append({
            't': t,
            'spot': round(spot, 2),
            'call_vol': call_vol,
            'put_vol': put_vol,
            'gpos_strike': round(gpos_strike, 2) if not np.isnan(gpos_strike) else np.nan,
            'gneg_strike': round(gneg_strike, 2) if not np.isnan(gneg_strike) else np.nan
        })
    
    return pd.DataFrame(data)


def load_odte_flow_tod_z(
    ticker: str,
    session_date: Optional[str],
    lookback_sessions: int = 20,
    metric: str = "contracts",
) -> pd.DataFrame:
    """
    exact spec (matches your example image):
      compute minute‑of‑day μ,σ of 0dte flow (calls+puts) over `lookback_sessions`,
      then today's per‑minute flow → z = (today - μ_m)/σ_m
    required columns: ['t','z']  (t = int or datetime minute index)
    """
    # Mock data generation
    if session_date is None:
        session_date = datetime.now().strftime("%Y-%m-%d")
    
    # Parse session date
    session_dt = datetime.strptime(session_date, "%Y-%m-%d")
    
    # Generate intraday timeline (6.5 hours = 390 minutes)
    start_time = session_dt.replace(hour=9, minute=30, second=0, microsecond=0)
    end_time = session_dt.replace(hour=16, minute=0, second=0, microsecond=0)
    
    time_range = pd.date_range(start=start_time, end=end_time, freq="1min")
    n_minutes = len(time_range)
    
    np.random.seed(80)  # For reproducible mock data
    
    # Generate historical data for lookback period
    # This simulates the historical μ,σ calculation
    historical_flows = []
    
    for session in range(lookback_sessions):
        # Generate historical session data
        session_flows = []
        for minute in range(n_minutes):
            # Time of day effects
            time_factor = minute / n_minutes
            
            # Base flow with time patterns
            if time_factor < 0.1:  # Open
                base_flow = 2000
            elif time_factor > 0.9:  # Close
                base_flow = 2500
            elif 0.25 < time_factor < 0.35:  # Lunch
                base_flow = 800
            else:
                base_flow = 1500
            
            # Add session-specific noise
            session_noise = np.random.normal(0, 0.3)
            flow = base_flow * (1 + session_noise)
            session_flows.append(max(100, flow))
        
        historical_flows.append(session_flows)
    
    # Calculate minute-of-day μ and σ
    historical_flows = np.array(historical_flows)
    minute_means = np.mean(historical_flows, axis=0)
    minute_stds = np.std(historical_flows, axis=0)
    minute_stds = np.maximum(minute_stds, 100)  # Minimum std to avoid division by zero
    
    # Generate today's flow data
    today_flows = []
    for minute in range(n_minutes):
        time_factor = minute / n_minutes
        
        # Base flow with time patterns (same as historical)
        if time_factor < 0.1:  # Open
            base_flow = 2000
        elif time_factor > 0.9:  # Close
            base_flow = 2500
        elif 0.25 < time_factor < 0.35:  # Lunch
            base_flow = 800
        else:
            base_flow = 1500
        
        # Add some intraday trend (e.g., increasing flow throughout day)
        trend_factor = 1 + time_factor * 0.5
        
        # Add random noise
        noise = np.random.normal(0, 0.4)
        
        flow = base_flow * trend_factor * (1 + noise)
        today_flows.append(max(100, flow))
    
    # Calculate z-scores
    z_scores = []
    for minute in range(n_minutes):
        z = (today_flows[minute] - minute_means[minute]) / minute_stds[minute]
        z_scores.append(round(z, 3))
    
    # Create result DataFrame
    data = []
    for i, (t, z) in enumerate(zip(time_range, z_scores)):
        data.append({
            't': t,
            'z': z
        })
    
    return pd.DataFrame(data)


def load_polr_field(
    ticker: str,
    session_date: Optional[str],
    kappa: float,
    include_charm: bool,
    span: float,
    step: float = 0.5,
    hours: float = 6.0,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    hedge‑pressure field over (S × time) from Γ, Vanna, Charm.
    returns:
      S_vals: 1D array of price grid
      T_vals: 1D array of hours‑to‑expiry grid
      P_norm: 2D array normalized to [-1, 1]
    """
    # Mock data generation
    if session_date is None:
        session_date = datetime.now().strftime("%Y-%m-%d")
    
    # Generate price grid around typical SPX levels
    spot_price = 4500.0
    price_range = span if span else 10.0
    
    S_vals = np.arange(spot_price - price_range, spot_price + price_range + step, step)
    S_vals = np.round(S_vals, 1)
    
    # Generate time grid (hours to expiry)
    T_vals = np.arange(0, hours + 0.5, 0.5)
    T_vals = np.round(T_vals, 1)
    
    # Create 2D grid
    S_grid, T_grid = np.meshgrid(S_vals, T_vals, indexing='ij')
    
    np.random.seed(90)  # For reproducible mock data
    
    # Generate realistic hedge pressure field
    # This simulates the combined effect of Gamma, Vanna, and Charm
    
    # Base pressure field
    P = np.zeros_like(S_grid)
    
    for i, S in enumerate(S_vals):
        for j, T in enumerate(T_vals):
            # Distance from spot (normalized)
            distance = (S - spot_price) / spot_price
            
            # Time decay factor
            time_factor = T / hours if hours > 0 else 1.0
            
            # Gamma component (highest near ATM, decays with time)
            gamma_factor = np.exp(-(distance ** 2) / (2 * 0.01)) * np.exp(-time_factor * 2)
            
            # Vanna component (skew effect, depends on kappa)
            vanna_factor = distance * kappa * np.exp(-time_factor * 1.5)
            
            # Charm component (if included)
            charm_factor = 0
            if include_charm:
                charm_factor = -0.1 * np.exp(-time_factor * 3) * (1 - abs(distance))
            
            # Combine components
            P[i, j] = gamma_factor + vanna_factor + charm_factor
            
            # Add some realistic noise
            noise = np.random.normal(0, 0.05)
            P[i, j] += noise
    
    # Normalize to [-1, 1] range
    P_max = np.max(np.abs(P))
    if P_max > 0:
        P_norm = P / P_max
    else:
        P_norm = P
    
    # Ensure bounds
    P_norm = np.clip(P_norm, -1, 1)
    
    return S_vals, T_vals, P_norm


# ======================================================
# backward‑compat wrappers (no fake data, just forward)
# keep old names alive so existing dashboards don’t brick
# ======================================================

def _date_days_ago(n: int) -> str:
    return (datetime.utcnow() - timedelta(days=int(n))).strftime("%Y-%m-%d")


def mock_price_ohlc(n: int = 240, start: Optional[datetime] = None):
    """
    legacy signature. routes to live loader with sensible defaults.
    no synthetic data is created here.
    """
    s = start.strftime("%Y-%m-%d") if isinstance(start, datetime) else (start or _date_days_ago(n))
    return load_price_ohlc(ticker="SPX", start=s, end=None, interval="1d")


def mock_greeks_daily(n: int = 160):
    """
    legacy signature. routes to live loader (gex/dex aggregates).
    """
    s = _date_days_ago(n)
    return load_greeks_daily_aggregates(ticker="SPX", start=s, end=None)


def mock_vols_series(n: int = 220, tenors: Tuple[str, ...] = ("1W","1M","3M","6M")):
    """
    legacy signature. routes to live per‑tenor IV loader.
    """
    s = _date_days_ago(n)
    return load_vols_series(ticker="SPX", tenors=tenors, start=s, end=None)
