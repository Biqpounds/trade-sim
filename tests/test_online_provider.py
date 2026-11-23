"""Exercise the actual adapter with provider-shaped frames and no network."""
from datetime import datetime, timezone
from types import SimpleNamespace

import pandas as pd
import pytest

from market_provider import ProviderError, YFinanceProvider

NOW=datetime(2026,11,16,16,0,tzinfo=timezone.utc)


class YFPricesMissingError(Exception):
    pass


def adapter(intraday_error=None, duplicate=False):
    index=pd.to_datetime(['2026-11-16T15:58:00Z','2026-11-16T15:59:00Z','2026-11-16T16:00:00Z']).tz_convert('America/New_York')
    minute=pd.DataFrame({'Close':[100,101,999]},index=index)
    if duplicate:minute=pd.concat([minute,minute.iloc[1:2]])
    daily=pd.DataFrame({'Close':[96,98,102],'Stock Splits':[0,0,0]},
                       index=pd.to_datetime(['2026-11-12','2026-11-13','2026-11-16']).tz_localize('America/New_York'))
    calls=[]
    class Ticker:
        def history(self,**kwargs):
            calls.append(kwargs)
            if kwargs['interval']=='1m':
                if intraday_error:raise intraday_error
                return minute
            return daily
        def get_history_metadata(self):
            return {'currency':'USD','exchangeTimezoneName':'America/New_York',
                    'currentTradingPeriod':{'regular':{'end':int(datetime(2026,11,16,21,0,tzinfo=timezone.utc).timestamp())}}}
    provider=YFinanceProvider.__new__(YFinanceProvider)
    provider.yf=SimpleNamespace(Ticker=lambda symbol:Ticker())
    return provider,calls


def test_adapter_uses_completed_minutes_and_explicit_adjustment_flags():
    provider,calls=adapter()
    data=provider.fetch('AAPL',now=NOW)
    assert data['quote']=={'price':'101','kind':'minute','observed_at':'2026-11-16T16:00:00Z'}
    assert data['bars'][-1]['complete'] is False
    assert all(call['auto_adjust'] is False and call['prepost'] is False and call['timeout']<=10 for call in calls)
    assert data['coverage_end']=='2026-11-16'


def test_missing_intraday_can_use_verified_completed_daily_close():
    provider,calls=adapter(YFPricesMissingError('No intraday'))
    data=provider.fetch('AAPL',now=NOW)
    assert data['quote']=={'price':'98','kind':'daily','observed_at':'2026-11-13'}
    assert len(calls)==2


def test_rate_limit_does_not_trigger_extra_fallback_requests():
    provider,calls=adapter(RuntimeError('Too many requests'))
    with pytest.raises(ProviderError) as error:provider.fetch('AAPL',now=NOW)
    assert error.value.rate_limited and len(calls)==1


def test_conflicting_or_unordered_minute_frame_is_rejected():
    provider,calls=adapter(duplicate=True)
    with pytest.raises(ProviderError):provider.fetch('AAPL',now=NOW)
