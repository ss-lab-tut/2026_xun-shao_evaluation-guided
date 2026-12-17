from pathlib import Path
from urllib.request import urlretrieve
from urllib.parse import quote
from annual import verify
p=Path('../inputs')
p.mkdir(exist_ok=True)
def source(remote,local,sha):
 dest=p/local
 if not dest.exists():urlretrieve("https://raw.githubusercontent.com/"+quote(remote),dest)
 verify(dest,sha)
prefix='mbossert2000/ENE6301/98a4fc7b3b183303b8e6710b8778259c99331f0a/data/'
for yr,h in [(10,'e752ddfea0a9295ffb8c28b83e0cdd5dff030ab4'),(11,'02f8feed9a6e3be9246b849f6bd74f9cb7049add'),(12,'a12bbf2bc296db0d6e39206fbacd1ba4ceada631')]:
 source(prefix+f'20{yr}-20{yr+1} Solar home electricity data'+('' if yr==10 else ' v2')+'.csv',f'aus{yr}.csv',h)
source('RamsMorales/introDSProject/314ef4cee9bf06ccbcaf658dcffa4b90778c7307/data/2018_smd_hourly.xlsx','rhode.xlsx','d8b5595b3a0acf28edb25ee8eeec18d81dab35f9')
