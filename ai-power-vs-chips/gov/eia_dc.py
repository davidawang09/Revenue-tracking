"""Find EIA-860M generators tied to data centers.
Usage: python3 -I eia_dc.py <eia860m.xlsx> <out.tsv>"""
import sys, re
import pandas as pd
xl, out = sys.argv[1], sys.argv[2]
def load(sheet):
    df = pd.read_excel(xl, sheet_name=sheet, header=2)
    df = df[pd.to_numeric(df["Nameplate Capacity (MW)"], errors="coerce").notna()].copy()
    df["MW"] = pd.to_numeric(df["Nameplate Capacity (MW)"])
    return df
pl = load("Planned"); pl["sheet"] = "planned"
op = load("Operating"); op["sheet"] = "operating"
op = op[pd.to_numeric(op["Operating Year"], errors="coerce") >= 2024].copy()
op["Planned Operation Year"] = op["Operating Year"]; op["Planned Operation Month"] = op["Operating Month"]
df = pd.concat([pl, op], ignore_index=True)
kw = (r"data ?cent|\bdc\b|digital|compute|\bai\b|crusoe|x\.?ai|colossus|meta\b|facebook|google|microsoft|amazon|aws|oracle|openai|stargate|"
      r"vantage|qts|aligned|cyrusone|switch|equinix|stack infra|edgecore|tract|lancium|fermi|pacifico|voltagrid|socrates|williams|"
      r"bloom|energy transfer|hut 8|iren|iris energy|cipher|terawulf|core scientific|galaxy|helios|applied digital|poolside|coreweave|"
      r"nebius|lambda|hyperion|prometheus|jupiter|frontier|abilene|shackelford|milam|homer city|tallgrass|cheyenne|proenergy|solaris|"
      r"liberty|primary digital|joule|chevron|engine no|hypergrid|matador|vineyard|hpc|hyperscale|cloud|server|bitcoin|mining|crypto|riot|marathon|mara\b")
name = (df["Entity Name"].astype(str) + " | " + df["Plant Name"].astype(str)).str.lower()
df["kw"] = name.str.contains(kw, regex=True)
gas = df["Energy Source Code"].isin(["NG"]) | df["Technology"].astype(str).str.contains("Fuel Cell|Natural Gas", regex=True)
cisec = df["Sector"].astype(str).str.contains("Commercial|Industrial")
df["btm_like"] = gas & cisec & (df["MW"] >= 1)
sel = df[df["kw"] | df["btm_like"]].copy()
g = sel.groupby(["sheet", "Entity Name", "Plant Name", "Plant State", "County", "Balancing Authority Code", "Sector", "Technology", "Status" if "Status" in sel else "sheet"], dropna=False).agg(
    MW=("MW", "sum"), units=("MW", "size"), y0=("Planned Operation Year", "min"), y1=("Planned Operation Year", "max"), kw=("kw", "max")).reset_index()
g = g.sort_values("MW", ascending=False)
g.to_csv(out, sep="\t", index=False)
print("rows", len(sel), "plant-groups", len(g))
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 38); pd.set_option("display.max_rows", 200)
cols = ["sheet", "Entity Name", "Plant Name", "Plant State", "County", "Balancing Authority Code", "Sector", "Technology", "Status", "MW", "units", "y0", "y1", "kw"]
print(g[g["MW"] >= 20][cols].head(120).to_string(index=False))
