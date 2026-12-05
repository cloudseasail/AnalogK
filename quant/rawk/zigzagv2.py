# ZigZag V2, polars dataframe, with all vectorized operations
import polars as pl

class ZigZag():
    def __init__(self, counting=True):
        self.pivots = pl.DataFrame()
        self.counting = counting

    def _calc_pivots(self, bars:pl.DataFrame):
        if len(bars) > 2:
            if self.counting:
                bars = bars.with_row_index("index")
                bars = bars.with_columns(pl.lit(0).cast(pl.UInt32).alias('count'))
                
            pivot_high_exp = (pl.col("high")>=pl.col("high").shift(1)) & (pl.col("high")> pl.col("high").shift(-1))
            pivot_low_exp = (pl.col("low")<=pl.col("low").shift(1)) & (pl.col("low")< pl.col("low").shift(-1))
            calc_exps = [
                pl.when(pivot_high_exp & pivot_low_exp).then(0)
                .when(pivot_high_exp).then(1)
                .when(pivot_low_exp).then(-1)
                .otherwise(None)
                .alias("pivot")
            ]
            bars = bars.with_columns(calc_exps).drop_nulls()
    
        else:
            return pl.DataFrame()

        return bars

    def _revise_undecided_pivots(self, bars:pl.DataFrame):
        if len(bars) > 1:
            # remove zeros
            loop_count = 0
            while bars.filter(pl.col("pivot")==0).shape[0]>0:
                bars = bars.with_columns([
                    pl.when(pl.col("pivot")==0).then(
                    pl.col('pivot').shift(1)*-1)
                    .otherwise(pl.col('pivot'))
                    .alias("pivot")
                ]).drop_nulls()
                loop_count += 1
            print(f"ZigZag _revise_undecided_pivots, loop_count: {loop_count}")
        else:
            return pl.DataFrame()
        return bars

    def _remove_continious_runs(self, bars:pl.DataFrame):
        if len(bars) > 0:
            # correct way is to keep lowest or highest pivot in each run
            pivot = bars.with_columns(
                # 给连续相同的 pivot 分组
                pl.col("pivot").rle_id().alias("group_id")
            ).with_columns([
                # 计算每个连续分组的极值（关键：不使用 agg，避免变成 list）
                pl.col("low").min().over("group_id").alias("min_low"),
                pl.col("high").max().over("group_id").alias("max_high"),
            ]).filter(
                # 向量化条件筛选：-1 保留 low 最小；1 保留 high 最大
                pl.when(pl.col("pivot") == -1)
                .then(pl.col("low") == pl.col("min_low"))
                .otherwise(pl.col("high") == pl.col("max_high"))
            ).group_by("group_id", maintain_order=True).agg(
                pl.all().last()  # 直接取每组最后一行
            ).select(bars.columns)  # 恢复原始列顺序    

            # still have continious runs，keep only the last one
            # pivot = bars.filter([
            #     pl.col('pivot')!=pl.col('pivot').shift(-1)
            # ]).drop_nulls()
             # refill the last one because null dropped
            # if bars[-1, 'datetimef'] > pivot[-1, 'datetimef']:
            #     if pivot[-1, 'pivot'] != bars[-1, 'pivot']:    
            #         pivot = pivot.extend(bars[-1])
            
        else:
            return pl.DataFrame()
        return pivot

    def _calc_pct(self, bars:pl.DataFrame):
        if len(bars) < 2:
            return pl.DataFrame()

        pivots = bars
        loop_count = 0
        while True:
            bars = pivots.clone()
            bars = bars.with_columns([
                pl.when(pl.col('pivot')>0)
                .then(((pl.col('high')-pl.col('low').shift(1))/pl.col('low').shift(1)))
                .otherwise((pl.col('low')-pl.col('high').shift(1))/pl.col('high').shift(1))
                .alias("pct"),
            ])

            # pct 和 pivot 不匹配的行，删除，同时删除前一行让其重新连接
            pivots = bars.with_columns([
                (((pl.col('pivot') > 0) & (pl.col('pct') <= 0)) | ((pl.col('pivot') < 0) & (pl.col('pct') >= 0))).alias('pct_mismatch')
            ])
            if pivots['pct_mismatch'].sum() > 0:
                pivots = pivots.with_columns([
                    pl.col('pct_mismatch').shift(-1).fill_null(False).alias('pct_mismatch_prev')
                ]).filter(~(pl.col('pct_mismatch') | pl.col('pct_mismatch_prev')))\
                .drop(['pct_mismatch', 'pct_mismatch_prev'])
            else:
                pivots = pivots.drop('pct_mismatch')
                break
            loop_count += 1
            if loop_count > 3:
                print("ZigZag _calc_pct, loop_count > 3, break")
                break
        print(f"ZigZag _calc_pct, loop_count: {loop_count}")

        return pivots.drop_nulls()

    
    def _calc_count(self, bars:pl.DataFrame):
        if len(bars) > 1:
            bars = bars.with_columns([
                (pl.col("index") - pl.col("index").shift(1))
                .fill_null(pl.col("index")).alias("count")
            ])
        else:
            return pl.DataFrame()
        return bars

    def process_bars(self, bars:pl.DataFrame):
        self.pivots = pl.DataFrame()
        # calc pivot points
        bars = self._calc_pivots(bars)

        bars = self._revise_undecided_pivots(bars)

        pivots = self._remove_continious_runs(bars)

        pivots = self._calc_pct(pivots)

        if self.counting:
            pivots = self._calc_count(pivots)
        self.pivots = pivots

        return pivots

    def update_bars(self, bars:pl.DataFrame):
        if len(self.pivots) == 0:
            return self.process_bars(bars)

        d = self.pivots[-1, 'datetimef']
        bars = bars.filter(pl.col('datetimef') >= d)
        pivots = self._calc_pivots(bars)
        if len(pivots) > 0:
            pivots = pivots.with_columns(pl.lit(0).cast(pl.Float64).alias('pct'))
            # add previous pivot back 
            if self.counting:
                pivots = self.pivots[-1].with_columns(pl.lit(0).cast(pl.UInt32).alias('index')).vstack(pivots)
            else:
                pivots = self.pivots[-1].vstack(pivots)
            pivots = self._revise_undecided_pivots(pivots)
            pivots = self._remove_continious_runs(pivots)
            pivots = self._calc_pct(pivots)
            if self.counting:
                pivots = self._calc_count(pivots)
            
            if len(pivots) > 0:
                pivots = pivots.filter(pl.col('datetimef')>d)
                self.pivots = self.pivots.vstack(pivots)
        return pivots
