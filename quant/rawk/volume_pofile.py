import polars as pl


class VolumeProfile:
    BID_VOL = 'bid'
    ASK_VOL = 'ask'
    def __init__(self, footprint=None) -> None:
        self.footprint = footprint
        self.datetimef = footprint.datetimef
        self._delta_until_high = None
        self._delta_until_low = None
        self._delta_after_high = None
        self._delta_after_low = None
        self._delta = None
        self.price_map_delta_cum = None
        self.price_map_delta_recur = None
    @property
    def delta_until_high(self):
        if self._delta_until_high is None:
            self._delta_until_high = self.footprint.filter(pl.col('price')==self.footprint['price'].max())[0, 'delta_cum']
        return self._delta_until_high
    @property
    def delta_until_low(self):
        if self._delta_until_low is None:
            self._delta_until_low = self.footprint.filter(pl.col('price')==self.footprint['price'].min())[0, 'delta_cum']
        return self._delta_until_low
    @property
    def delta(self):
        if self._delta is None:
            self._delta = self.footprint[self.BID_VOL].sum() - self.footprint[self.ASK_VOL].sum()
        return self._delta
    @property
    def delta_after_high(self):
        if self._delta_after_high is None:
            self._delta_after_high = self.delta - self.delta_until_high
        return self._delta_after_high
    @property
    def delta_after_low(self):
        if self._delta_after_low is None:
            self._delta_after_low = self.delta - self.delta_until_low
        return self._delta_after_low
    
    def delta_cum_by_price(self, price):
        if self.price_map_delta_cum is None:
            self.price_map_delta_cum = {}
            for i in range(len(self.footprint)):
                p = self.footprint[i, 'price']
                self.price_map_delta_cum[p] = self.footprint[i, 'delta_cum']
        if price not in self.price_map_delta_cum:
            return None
        return self.price_map_delta_cum[price]
    
    def delta_recur_by_price(self, price):
        if 'delta_recur' not in self.footprint.columns:
            return None
        if self.price_map_delta_recur is None:
            self.price_map_delta_recur = {}
            for i in range(len(self.footprint)):
                p = self.footprint[i, 'price']
                self.price_map_delta_recur[p] = self.footprint[i, 'delta_recur']
        if price not in self.price_map_delta_recur:
            return None
        return self.price_map_delta_recur[price]
    
class VolumeProfileBars:
    def __init__(self):
        self.vps = {}
    
    def add(self, footprint:pl.DataFrame):
        footprint.datetimef = footprint[0, 'datetimef']
        self.vps[footprint.datetimef] = VolumeProfile(footprint)
    
    def calc_delta_recur_all(self): 
        for vp in self.vps.values():
            self.calc_delta_recur(vp)

    def calc_delta_recur(self, vp:VolumeProfile):
        if 'delta_recur'  in vp.footprint.columns:
            return vp
        vps_keys = [k for k,v in self.vps.items() if k < vp.datetimef]
        vps_keys = sorted(vps_keys, reverse=True)
        if len(vps_keys) > 10:
            delta_recur_arr = []
            for i in range(len(vp.footprint)):
                p = vp.footprint[i, 'price']
                delta_recur = None
                for key in vps_keys:
                    vpiter= self.vps[key]
                    dcp = vpiter.delta_cum_by_price(p)
                    if dcp is not None:
                        body = [v for k,v in self.vps.items() if k > vpiter.datetimef and k < vp.datetimef]
                        delta_recur = (vpiter.delta - dcp) +  \
                            sum([v.delta for v in body]) + \
                            vp.delta_cum_by_price(p)
                        break
                    else:
                        delta_recur = 0
                delta_recur_arr.append(delta_recur)
            vp.footprint = vp.footprint.with_columns(pl.lit(pl.Series(delta_recur_arr, dtype=pl.Float64)).alias('delta_recur'))
        return vp

    def calc_price_tick(self, head=100):
        if len(self.vps) <= 10:
            return 0
        vps = pl.concat([vp.footprint[['price']] for vp in list(self.vps.values())[:head]])
        vps = vps.filter(pl.col('price') != 0)
        vps = vps['price'].unique().sort()
        return vps.diff().min()
    
    def calc_vol_mean(self, head=100):
        if len(self.vps) <= 10:
            return 0
        vps = pl.concat([vp.footprint[[VolumeProfile.BID_VOL, VolumeProfile.ASK_VOL]] for vp in list(self.vps.values())[:head]])
        m = pl.concat([vps[VolumeProfile.BID_VOL], vps[VolumeProfile.ASK_VOL]])
        return m.filter(m != 0).mean()
   
