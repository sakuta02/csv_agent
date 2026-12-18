import ast
import operator

BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.BitAnd: operator.and_,
    ast.BitOr: operator.or_,
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}

UNARY = {
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
    ast.Invert: operator.invert,
}

FUNCTIONS = {"len": len, "round": round, "abs": abs, "sum": sum}

PROPERTIES = set("""
    shape columns index size empty dtype dtypes loc iloc str dt
    year month day hour quarter dayofweek days
""".split())

METHODS = set("""
    abs all any assign astype between clip contains corr count cummax cummin
    cumsum describe diff drop drop_duplicates dropna duplicated endswith
    eq fillna first ge groupby gt head idxmax idxmin isin isna isnull
    last le lower lt max mean median min mode mul ne nlargest notna notnull
    nsmallest nunique pct_change quantile rank rename reset_index round
    set_index shift sort_index sort_values startswith std strip sum tail
    to_dict to_list to_period tolist unique upper value_counts var where
""".split())

PANDAS_FUNCTIONS = {"to_datetime", "to_numeric", "cut", "crosstab", "isna"}
