"""Builds versions/biz_explainers-20261102-desk.json: the McDonald's video rebuilt after the
2026-12-16 visual study (evidence desk, scene-first hook, argued body, a twist every 60-90 s).
Run: python versions/build_mcd_desk.py"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLD = json.loads((ROOT / "queue" / "biz_explainers-20261102.json").read_text())


# --- desk items -----------------------------------------------------------------------
def P(image, at=None, label=None, cutout=False, broll=None, **kw):
    return {"kind": "photo", "image": image, "at": at, "label": label, "cutout": cutout, **({"broll": broll} if broll else {}), **kw}
def CL(broll, at=None, label=None, **kw):
    return {"kind": "clip", "broll": broll, "at": at, "label": label, **kw}
def H(text, at=None, source="", date="", highlight=None, **kw):
    return {"kind": "headline", "text": text, "at": at, "source": source, "date": date, "highlight": highlight, **kw}
def S(text, at=None, **kw):
    return {"kind": "stamp", "text": text, "at": at, **kw}
def PR(value, at=None, label=None, **kw):
    return {"kind": "price", "value": value, "at": at, "label": label, **kw}
def W(text, at=None, **kw):
    return {"kind": "word", "text": text, "at": at, **kw}
def N(value, at=None, label=None, **kw):
    return {"kind": "count", "value": value, "at": at, "label": label, **kw}
def T(text, at=None, **kw):
    return {"kind": "note", "text": text, "at": at, **kw}
def R(title, lines, at=None, total=None, **kw):
    return {"kind": "receipt", "title": title, "lines": lines, "at": at, "total": total, **kw}
def K(title, lines, at=None, **kw):
    return {"kind": "card", "title": title, "lines": lines, "at": at, **kw}
def LINK(a, b, at=None, label=None):
    return {"kind": "string", "from": a, "to": b, "at": at, "label": label}
def ARROW(a, b, at=None, label=None):
    return {"kind": "arrow", "from": a, "to": b, "at": at, "label": label}


def desk(*items, wide=None, surface="desk"):
    v = {"type": "desk", "surface": surface, "items": [{k: x for k, x in it.items() if x is not None} for it in items]}
    if wide:
        v["wide"] = wide
    return v


def clip(q, tag=None):
    return {"type": "clip", "broll": q, **({"tag": tag} if tag else {})}


SEG = []
# Music mood per chapter (autopilot/musicplan.py): tension cold open, light set-up, vintage groove for the
# 1955 story, driving electronic for the mechanism, tension for the money trail, dark for the fallout,
# a build for the verdict.
MUSIC = {"": "tension_pulse", "The official story": "curious_light", "The landlord": "groove_beat",
         "The money machine": "synth_retro", "Follow your ten dollars": "tension_pulse",
         "The breaking point": "dark_ambient", "The verdict": "cinematic_build"}


def seg(narration, visual, broll="fast food restaurant", chapter=""):
    s = {"narration": narration, "broll_query": broll, "on_screen": "", "chapter": chapter, "visual": visual}
    if chapter or not SEG:
        s["music"] = MUSIC[chapter]
    SEG.append(s)


# ===== HOOK (scene first, answer withheld) =========================================
seg("In twenty twenty-four, a photo from a highway rest stop in Connecticut went viral.",
    desk(CL("highway rest stop cars", at="highway", label="I-95, Connecticut"),
         P("McDonald's menu board", at="photo", label="The photo", broll="fast food menu board")),
    "highway rest stop")
seg("A Big Mac meal. Eighteen dollars.",
    desk(P("Big Mac", at="Big", label="Big Mac meal", cutout=True),
         PR("$18", at="Eighteen", label="one meal"),
         S("$18", at="dollars", sfx="")))
seg("McDonald's said it was one restaurant out of more than thirteen thousand.",
    desk(H("The $18 Big Mac meal? One restaurant in 13,700", at="McDonald's", highlight="One restaurant in 13,700",
           source="McDonald's USA open letter", date="May 2024"),
         P("McDonald's restaurant sign", at="one", label="1 of 13,700+", broll="fast food restaurant sign", pos=[0, 560])))
seg("The people who own the restaurants said their profits were falling.",
    desk(P("McDonald's restaurant exterior", at="people", label="Owner-operated", broll="fast food restaurant exterior"),
         T("profits ↓", at="falling")))
seg("And the customers? A lot of them simply stopped coming.",
    desk(CL("empty fast food restaurant interior", at="customers", label="Lunch rush?"),
         S("EMPTY", at="stopped")))
seg("So if the owners aren't getting richer, and you're paying more than ever, where is all that money going?",
    desk(PR("$18", at="owners", label="your meal", pos=[-520, 120]),
         P("cash register", at="paying", label="You", broll="paying at cash register", pos=[480, 100]),
         W("WHERE'S THE MONEY?", at="where", pos=[0, -330], h=170, color="gold"),
         LINK(0, 1, at="going", label="?"), wide="where"))
seg("Because McDonald's itself just made twelve point four billion dollars in operating profit in a single year.",
    desk(N("$12.4B", at="twelve", label="McDonald's operating profit, 2025", h=230),
         CL("money counting machine", at="operating", label="One year", pos=[0, 520])))
seg("And about nine dollars in every ten of its restaurant profit came from restaurants it doesn't even run.",
    desk(N("9 in 10", at="nine", label="of restaurant profit", h=230),
         P("McDonald's restaurant exterior", at="restaurants", label="Not run by McDonald's", broll="fast food restaurant exterior", pos=[0, 520]),
         S("SOMEONE ELSE RUNS IT", at="doesn't", h=110)))
seg("By the end of this, you'll know which slice of your Big Mac pays for that, and why the owners can't say no to it.",
    desk(P("Big Mac", at="Big", label="Your Big Mac", cutout=True),
         T("which slice?", at="slice"),
         S("CAN'T SAY NO", at="say", h=120)))

# ===== 1. The excuse =================================================================
seg("Here's the explanation you usually hear. Everything got more expensive.",
    desk(H("Prices are up because costs are up", at="explanation", highlight="costs are up",
           source="The usual explanation", date=""),
         W("EVERYTHING", at="Everything", color="red")), chapter="The official story")
seg("Beef. Buns. Paper cups. Wages. And that part is true.",
    desk(CL("beef patties grill", at="Beef", label="Beef"),
         CL("burger buns bakery", at="Buns", label="Buns", pos=[620, -160]),
         CL("paper cups stack", at="Paper", label="Paper", pos=[-620, 140]),
         CL("fast food worker kitchen", at="Wages", label="Wages", pos=[560, 330]),
         S("TRUE", at="true", color="green"), wide="And"))
seg("In a survey of franchise owners, ninety-nine percent said they were paying more for food and paper.",
    desk(K("Owners' survey, 2026", ["Food and paper costs up?", "99% said YES"], at="survey"),
         N("99%", at="ninety", label="paying more")))
seg("Wages went up too. In April twenty twenty-four, California set a twenty dollar minimum wage for most fast food workers.",
    desk(CL("fast food worker drive thru window", at="Wages", label="Wages"),
         H("California fast food minimum wage: $20 an hour", at="California", highlight="$20 an hour", source="California law", date="April 2024", pos=[0, 470])),
    "fast food worker")
seg("McDonald's own numbers say the average Big Mac went from four dollars thirty-nine in twenty nineteen, to five twenty-nine in twenty twenty-four.",
    desk(PR("$4.39", at="four", label="2019", pos=[-450, 0], focus=True, h=260),
         PR("$5.29", at="five", label="2024", pos=[450, 0], focus=True, h=300),
         ARROW(0, 1, at="twenty twenty-four", label="+21%"),
         wide="twenty twenty-four"), "burger close up")
seg("One McDonald's executive put the average menu item at about forty percent more than before the pandemic.",
    desk(R("MENU, AVERAGE ITEM", [["2019", "$1.00"], ["2024", "$1.40"]], at="executive", total="+40%"),
         S("+40%", at="forty")))
seg("Forty percent in about five years. Ask yourself whether your paycheck did the same.",
    desk(N("+40%", at="Forty", label="menu prices"),
         T("your paycheck?", at="paycheck", pos=[600, 220])))
seg("So that's the official story. Costs went up, prices followed. But it leaves out one thing.",
    desk(H("Costs went up, prices followed", at="official", highlight="prices followed", source="The official story"),
         S("INCOMPLETE", at="leaves")))
seg("And remember, these are owners who paid a lot to get in. The franchise fee alone is forty-five thousand dollars, and opening a restaurant costs somewhere between one and a half and two point eight million.",
    desk(R("TO OPEN ONE McDONALD'S", [["Franchise fee", "$45,000"], ["Total investment", "$1.47M–$2.81M"]], at="franchise"),
         S("$2.8M", at="two", h=130)))
seg("With that kind of money on the line, you'd expect them to own the place. Most don't.",
    desk(P("McDonald's restaurant", at="own", label="Whose building?", broll="fast food restaurant exterior"),
         T("who owns this?", at="Most")))
seg("The owner of your local McDonald's usually doesn't own the building it's in.",
    desk(P("McDonald's restaurant building", at="owner", label="Your local McDonald's", broll="fast food restaurant building exterior"),
         S("NOT THEIR BUILDING", at="doesn't", h=110)))
seg("McDonald's does. And to see why, we have to go back to the nineteen fifties, and a man who didn't care much about burgers at all.",
    desk(W("McDONALD'S DOES", at="McDonald's", color="red", pos=[0, -250]),
         P("McDonald's 1950s restaurant", at="nineteen", label="1950s", broll="vintage diner 1950s", pos=[0, 260]),
         T("didn't care about burgers?", at="didn't", pos=[620, 200])))

# ===== 2. The landlord ================================================================
seg("April fifteenth, nineteen fifty-five. A milkshake mixer salesman named Ray Kroc opens his first McDonald's, in Des Plaines, Illinois.",
    desk(P("McDonald's Des Plaines museum", at="April", label="Des Plaines, Illinois, 1955"),
         P("Ray Kroc", at="Ray", label="Ray Kroc", cutout=True, pos=[640, 160]),
         T("sold milkshake mixers", at="milkshake", pos=[-620, -260])),
    "vintage restaurant", chapter="The landlord")
seg("The McDonald brothers had invented the fast system in California. Kroc had the rights to sell it. By the late fifties, his company is selling franchises across America.",
    desk(P("Original McDonald's San Bernardino", at="brothers", label="San Bernardino, California"),
         CL("vintage america road trip 1950s", at="franchises", label="Across America", pos=[680, 220])))
seg("It's growing fast. But the money is thin. Kroc takes one point nine percent of each restaurant's sales, and part of that goes to the McDonald brothers.",
    desk(R("EACH $100 OF SALES", [["Restaurant owner", "$98.10"], ["Kroc's company", "$1.90"]], at="money", mark=1),
         P("Original McDonald's San Bernardino", at="McDonald", label="The McDonald brothers' original")),
    "vintage restaurant")
seg("Then a finance man named Harry Sonneborn asks a different question.",
    desk(P("Harry Sonneborn", at="Harry", label="Harry Sonneborn", cutout=True, alt="HARRY SONNEBORN"),
         T("a different question", at="different")))
seg("What if McDonald's didn't just sell burgers? What if it owned the ground underneath them?",
    desk(CL("empty land lot aerial", at="ground", label="The ground"),
         W("OWN THE GROUND", at="owned", color="gold")), "empty land lot aerial")
seg("Sonneborn had been a finance executive at Tastee-Freez, the ice cream chain. He'd seen how franchises really made money, and how often they didn't.",
    desk(P("Tastee-Freez", at="Tastee", label="Tastee-Freez", broll="vintage ice cream stand"),
         K("HARRY SONNEBORN", ["Ex finance VP, Tastee-Freez", "Joins Kroc in the 1950s"], at="finance", pos=[700, 120])))
seg("His company, Franchise Realty, finds the site and controls the land. Then it rents the restaurant to the new owner.",
    desk(K("FRANCHISE REALTY", ["1. Find the site", "2. Control the land", "3. Rent it to the owner"], at="Franchise"),
         CL("aerial view suburban road", at="site", label="The site", pos=[640, 260])))
seg("The rent? McDonald's own cost, plus a markup of forty percent. Or a share of sales, if that came out higher.",
    desk(R("THE LEASE", [["McDonald's cost", "$100"], ["Markup", "+$40"], ["or % of sales", "if higher"]], at="rent", total="$140+"),
         S("+40%", at="forty")))
seg("And the clever part was how little cash it needed. The land was bought on long payment plans, and banks lent the money for the buildings.",
    desk(K("HOW IT WAS PAID FOR", ["Land: long payment plans", "Building: bank loans", "McDonald's cash: very little"], at="clever"),
         CL("bank building exterior", at="banks", label="The bank", pos=[700, 200])))
seg("The owner's rent paid those bills, and then some.",
    desk(T("owner", at="owner's", pos=[-500, 0]),
         T("the bank + McDonald's", at="bills", pos=[500, 0]),
         ARROW(0, 1, at="paid", label="rent"), wide="some"))
seg("For the owner, McDonald's was now three things at once. Their brand, their rule book, and their landlord.",
    desk(K("McDONALD'S IS NOW", ["1. Your brand", "2. Your rule book", "3. Your landlord"], at="owner"),
         S("LANDLORD", at="landlord")))
seg("Kroc later described it as the beginning of real income.",
    desk(T("\"the beginning of real income\"\n– Ray Kroc", at="Kroc", h=320, size=54),
         P("Ray Kroc", at="beginning", label="Ray Kroc", cutout=True, pos=[640, 120])))
seg("Now McDonald's gets paid twice. Once for the name. And once for the building.",
    desk(K("PAYMENT 1", ["The name", "a royalty on sales"], at="Once", pos=[-420, 0]),
         K("PAYMENT 2", ["The building", "rent on sales"], at="once for the building", pos=[420, 0], color="gold"),
         S("PAID TWICE", at="twice", pos=[0, -330]), wide="building"))
seg("And if an owner fails? The owner walks away. McDonald's keeps the land.",
    desk(CL("closed restaurant for lease sign", at="fails", label="Owner fails"),
         S("McDONALD'S KEEPS THE LAND", at="keeps", h=100)), "closed restaurant")
seg("It worked so well that in nineteen sixty-one, insurance companies lent the company one and a half million dollars. In the same year, Kroc bought out the McDonald brothers for two point seven million.",
    desk(K("1961", ["$1.5M loan from insurers", "Brothers bought out: $2.7M"], at="nineteen"),
         P("Original McDonald's San Bernardino", at="brothers", label="The brothers' original", pos=[680, 200])))
seg("The brothers' name stayed on every sign. Their share of the money did not.",
    desk(CL("McDonalds sign night", at="name", label="The name stays"),
         S("SHARE: $0", at="did")))
seg("By nineteen sixty there are about two hundred McDonald's. Every one of them paying rent.",
    desk(N("200", at="two", label="restaurants by 1960"),
         R("RENT ROLL, 1960", [["Store 1", "rent"], ["Store 2", "rent"], ["Store 3", "rent"], ["...", ""], ["Store 200", "rent"]], at="Every")))
seg("Remember that eighteen dollar meal? Hold on to it. Because this one idea is about to turn McDonald's into one of the biggest restaurant landlords in the world.",
    desk(PR("$18", at="eighteen", label="remember me?"),
         W("LANDLORD", at="landlords", color="red", pos=[0, 0], h=260),
         CL("aerial city fast food restaurants", at="idea", label="Today", pos=[0, 520])))

seg("And the man who built it? Sonneborn became the company's first president, then quit in nineteen sixty-seven after clashing with Kroc over how fast to expand. Almost nobody remembers his name. Every McDonald's still runs on his idea.",
    desk(P("Harry Sonneborn", at="man", label="Harry Sonneborn", cutout=True, alt="HARRY SONNEBORN"),
         K("HARRY SONNEBORN", ["1959: first president", "1967: resigns"], at="first", pos=[700, 140]),
         S("FORGOTTEN", at="nobody")))

# ===== 3. The money machine ===========================================================
seg("Today there are forty-five thousand three hundred and fifty-six McDonald's. About ninety-five percent are run by franchise owners.",
    desk(N("45,356", at="forty", label="McDonald's restaurants"),
         N("95%", at="ninety", label="run by franchise owners", pos=[0, 420])),
    "fast food restaurant", chapter="The money machine")
seg("And in its main markets, McDonald's owns about eighty percent of the buildings, and more than half of the land.",
    desk(P("McDonald's restaurant", at="main", label="Main markets", broll="fast food restaurant aerial"),
         K("OWNED BY McDONALD'S", ["Buildings: about 80%", "Land: about 56%"], at="eighty", pos=[700, 120])))
seg("Last year, it collected ten point four billion dollars in rent.",
    desk(N("$10.4B", at="ten", label="rent collected, 2025", color="red", h=240),
         CL("money counting machine", at="rent", pos=[0, 480])))
seg("The royalties, the fee for using the name, brought in about six billion.",
    desk(N("$10.4B", at="The", label="rent", pos=[-450, 0], color="red"),
         N("$6.0B", at="six", label="royalties", pos=[450, 0]), wide="six"))
seg("Picture one McDonald's on a busy highway corner. The owner runs it day and night, hires the crew, buys the fryers. McDonald's owns the corner.",
    desk(CL("drive thru night cars highway", at="Picture", label="One corner"),
         P("McDonald's restaurant exterior night", at="owner", label="Run by the owner", broll="fast food restaurant night", pos=[640, 200]),
         S("OWNED BY McDONALD'S", at="corner", h=100)))
seg("Read that again. McDonald's makes more money from rent than from anything else it sells, including the food in its own restaurants.",
    desk(R("McDONALD'S REVENUE, 2025", [["Rent", "$10.4B"], ["Food, own restaurants", "$9.7B"], ["Royalties", "$6.0B"]], at="Read", mark=0),
         S("RENT WINS", at="including")))
seg("And rent is the best kind of money a company can have. Leases usually run for twenty years. The cheque arrives whether the burgers are good or bad.",
    desk(K("WHY RENT IS GREAT MONEY", ["Lease: usually 20 years", "Paid every month", "Good burgers or bad"], at="rent"),
         S("STEADY", at="cheque")))
seg("Now compare the two kinds of restaurant it has.",
    desk(CL("fast food kitchen staff cooking", at="compare", label="Runs it", pos=[-480, 0]),
         P("McDonald's restaurant building", at="two", label="Rents it out", broll="fast food restaurant exterior", pos=[480, 0]),
         wide="restaurant"))
seg("The restaurants McDonald's runs itself, with its own cooks, fryers and managers, made it about one point four billion dollars in margin.",
    desk(CL("fast food kitchen fryer", at="restaurants", label="Company-run"),
         N("$1.4B", at="one", label="margin")))
seg("The restaurants it just rents out to owners? Thirteen point nine billion.",
    desk(P("McDonald's restaurant building", at="restaurants", label="Franchised", broll="fast food restaurant exterior"),
         N("$13.9B", at="Thirteen", label="margin", color="red")))
seg("Almost ten times more, for doing a lot less.",
    desk(N("$1.4B", at="Almost", label="runs it", pos=[-450, 0]),
         N("$13.9B", at="ten", label="rents it out", pos=[450, 0], color="red"),
         S("10×", at="doing", pos=[0, -320]), wide="ten"))
seg("Running restaurants is hard work. Owning the buildings is much easier. McDonald's figured out which one it wanted.",
    desk(CL("busy fast food kitchen", at="Running", label="Hard", pos=[-480, 0]),
         P("McDonald's restaurant building", at="Owning", label="Easy", broll="fast food restaurant exterior", pos=[480, 0]),
         wide="figured"))
seg("That's how McDonald's turns forty-six cents of every dollar of revenue into operating profit.",
    desk(R("EVERY $1 OF REVENUE", [["Costs", "$0.54"], ["Operating profit", "$0.46"]], at="McDonald's", mark=1),
         N("46%", at="forty", label="operating margin")))
seg("And here's the key to the whole thing. The rent and the royalties are a percentage of sales. Not profit. Sales.",
    desk(W("SALES", at="Sales", color="gold", h=320, pos=[0, 0]),
         S("NOT PROFIT", at="Not", pos=[0, 300]),
         K("THE LEASE", ["Rent: % of sales", "Royalty: % of sales"], at="percentage", pos=[700, -160])))
seg("So when your Big Mac costs more, McDonald's cut goes up automatically. Even if the owner's costs went up faster.",
    desk(PR("$5.29", at="Big", label="Big Mac", pos=[-600, 0]),
         N("↑", at="McDonald's", label="McDonald's cut", pos=[0, -200], color="gold"),
         T("owner's costs ↑↑", at="owner's", pos=[600, 180]),
         ARROW(0, 1, at="automatically"), wide="Even"))

# ===== 4. Follow ten dollars ==========================================================
seg("And this is where it gets uncomfortable for the people actually running your local restaurant.",
    desk(CL("fast food manager restaurant", at="uncomfortable", label="The owner"),
         T("it gets worse", at="running")), "fast food manager", chapter="Follow your ten dollars")
seg("Let's follow ten dollars you spend at the counter.",
    desk(CL("paying at fast food counter", at="follow", label="$10"),
         PR("$10", at="ten", label="your order")),
    "paying cash register")
seg("About fifty cents goes straight to McDonald's as a royalty. That's the five percent new restaurants pay since twenty twenty-four. It used to be four.",
    desk(R("YOUR $10", [["Royalty (5%)", "$0.50"]], at="fifty", total=None),
         T("was 4% until 2024", at="used", pos=[620, 200])))
seg("That one extra point sounds tiny. On a restaurant selling three point six million dollars a year, it's about thirty-six thousand dollars, every year.",
    desk(N("+1 point", at="extra", label="royalty"),
         N("$36,000", at="thirty", label="a year, one restaurant", color="red", pos=[0, 420])))
seg("At least another forty cents goes to advertising.",
    desk(R("YOUR $10", [["Royalty (5%)", "$0.50"], ["Advertising (4%+)", "$0.40"]], at="least"),
         CL("billboard advertising city", at="advertising", label="Ads", pos=[640, 100])))
seg("Then rent. Across the whole company, rent brings McDonald's even more than the royalties do.",
    desk(R("YOUR $10", [["Royalty (5%)", "$0.50"], ["Advertising (4%+)", "$0.40"], ["Rent", "more than royalty"]], at="Then", mark=2),
         S("RENT", at="rent")))
seg("So before the owner has bought one patty, or paid one worker, well over a dollar of your ten is already gone.",
    desk(CL("burger patty grill close up", at="patty", label="Not bought yet"),
         PR("$1+", at="dollar", label="already gone"),
         S("GONE", at="gone")))
seg("An average US franchise restaurant takes in about four million dollars a year.",
    desk(P("McDonald's drive thru", at="average", label="Average US franchise", broll="drive thru cars"),
         N("$4.06M", at="four", label="sales a year")))
seg("Before it pays for the building, a typical one keeps about a quarter of that as operating income. And the rent still has to come out of it.",
    desk(R("TYPICAL STORE", [["Sales", "$3.4M"], ["Food, staff, fees", "−$2.54M"], ["Left before rent", "$864K"]], at="Before", mark=2),
         S("RENT NEXT", at="rent")))
seg("This year, ninety-five percent of owners in one survey said their profit had fallen.",
    desk(K("Owners' survey, 2026", ["Profit fell?", "95% said YES"], at="This"),
         N("95%", at="ninety", label="profit fell", color="red")))
seg("About eight in ten said their cash flow couldn't cover what they need to keep reinvesting in the restaurant.",
    desk(N("8 in 10", at="eight", label="can't cover reinvestment", color="red"),
         CL("fast food restaurant interior old", at="reinvesting", pos=[0, 480])))
seg("So who sets the price of a Big Mac? Officially, the owners do.",
    desk(PR("$?", at="price", label="Big Mac"),
         H("Franchisees set their own prices", at="Officially", highlight="set their own prices", source="McDonald's USA open letter", date="May 2024")))
seg("But they're paying rent on every sale, usually on a twenty year lease, to the same company that sets the rules.",
    desk(K("THE LEASE", ["Term: 20 years", "Rent: on every sale", "Rules: McDonald's"], at="paying"),
         S("20 YEARS", at="twenty")))
seg("And now McDonald's wants many of them to remodel. About four hundred to seven hundred thousand dollars per restaurant, in twenty twenty-seven and twenty twenty-eight.",
    desk(CL("restaurant renovation construction", at="remodel", label="Remodel"),
         PR("$400K–$700K", at="four", label="per restaurant", h=280)), "construction renovation")
seg("When owners pushed back, the CEO's answer was: they've got a lot of borrowing capacity still.",
    desk(P("Chris Kempczinski", at="CEO", label="McDonald's CEO", cutout=True, alt="McDONALD'S CEO"),
         T("\"They've got a lot of borrowing capacity still.\"", at="they've", h=340, size=50, pos=[680, 160])))

# ===== 5. The breaking point ==========================================================
seg("For a while, it worked. Prices went up, and sales went up with them.",
    desk(CL("busy fast food drive thru line cars", at="worked", label="2021–2023"),
         N("↑", at="sales", label="sales", color="gold", pos=[640, -200])), "drive thru", chapter="The breaking point")
seg("Then, in July twenty twenty-four, McDonald's sales fell around the world for the first time since the pandemic.",
    desk(H("McDonald's global sales fall for the first time since the pandemic", at="July", highlight="first time since the pandemic",
           source="Company results", date="July 2024"),
         S("−1%", at="fell")))
seg("A few weeks earlier, McDonald's USA's president had published an open letter defending its prices, and calling the eighteen dollar meal an outlier.",
    desk(H("Open letter: the $18 Big Mac meal is an outlier", at="open", highlight="an outlier", source="McDonald's USA", date="May 2024"),
         S("OUTLIER?", at="outlier")))
seg("It was the first real sign that prices had hit a ceiling.",
    desk(W("CEILING", at="ceiling", color="red", pos=[0, -200]),
         PR("$18", at="prices", label="too far?", pos=[0, 200])))
seg("Customers had done the math on that eighteen dollar meal.",
    desk(PR("$18", at="eighteen", label="the meal"),
         T("no thanks", at="math", pos=[520, 220]),
         CL("person walking past restaurant", at="Customers", pos=[-620, 140])))
seg("By twenty twenty-five, fast food visits from lower income customers were down by double digits.",
    desk(N("−10%+", at="double", label="lower-income visits", color="red"),
         CL("empty fast food tables", at="lower", pos=[0, 480])))
seg("That's the exact group fast food was built to serve.",
    desk(CL("family eating fast food", at="group", label="Fast food's core customer"),
         S("LEAVING", at="built")))
seg("McDonald's answer? Deals. A five dollar meal in twenty twenty-four. Then Extra Value Meals, about fifteen percent off, in September twenty twenty-five.",
    desk(PR("$5", at="five", label="meal deal 2024", pos=[-420, 0], focus=True),
         PR("−15%", at="Extra", label="Extra Value Meals 2025", pos=[420, 0], focus=True),
         W("DEALS", at="Deals", color="gold", pos=[0, -330]), wide="September"))
seg("But here's the catch. A deal makes the meal cheaper, so sales fall, and McDonald's percentage shrinks a little.",
    desk(R("A $10 MEAL, DISCOUNTED", [["Price", "$8.50"], ["McDonald's %", "a bit less"]], at="catch"),
         S("THE CATCH", at="catch")))
seg("The owner still pays the same cooks, the same beef, and the same building. Their margin shrinks a lot.",
    desk(CL("fast food crew working kitchen", at="cooks", label="Same cooks"),
         T("margin ↓↓", at="shrinks", pos=[600, 200]),
         S("SQUEEZED", at="lot")))
seg("The landlord takes a slightly smaller slice. The tenant loses the meal.",
    desk(K("LANDLORD", ["slightly smaller slice"], at="landlord", pos=[-420, 0]),
         K("TENANT", ["loses the meal"], at="tenant", pos=[420, 0], color="gold"), wide="tenant"))

# ===== 6. The verdict =================================================================
seg("So where does the money from an eighteen dollar Big Mac meal actually go?",
    desk(PR("$18", at="eighteen", label="the meal", h=300),
         W("WHERE?", at="where", color="gold")), chapter="The verdict")
seg("Not mostly to the owner. Not to the cook. A slice comes off the top first, every single time, whatever the meal costs.",
    desk(CL("fast food worker counter", at="cook", label="Not them"),
         R("$18 MEAL", [["Off the top", "first"], ["Then food", "..."], ["Then staff", "..."], ["Then the owner", "what's left"]], at="slice", mark=0)))
seg("That's the machine Harry Sonneborn built in the nineteen fifties. McDonald's isn't really a burger company that owns some buildings. It's a landlord with a very famous menu.",
    desk(P("Harry Sonneborn", at="Harry", label="Harry Sonneborn", cutout=True, alt="HARRY SONNEBORN"),
         W("LANDLORD", at="landlord", color="red"),
         P("McDonald's menu board", at="menu", label="The menu", broll="fast food menu board", pos=[640, 260])))
seg("To be fair, McDonald's isn't doing nothing for that money. It picks the sites, takes on the land, runs the brand, and spends billions keeping the system going.",
    desk(K("WHAT McDONALD'S DOES", ["Picks the sites", "Owns the land", "Runs the brand"], at="fair"),
         CL("fast food restaurant construction new", at="sites", label="New sites", pos=[700, 200])))
seg("And plenty of owners still do well. But the deal has a direction. When times are good, both sides win. When times are hard, the owner feels it first.",
    desk(K("GOOD TIMES", ["Owner wins", "McDonald's wins"], at="good", pos=[-420, 0]),
         K("HARD TIMES", ["Owner hit first", "McDonald's: smaller dip"], at="hard", pos=[420, 0], color="gold"),
         wide="first"))
seg("In the twenty sixteen film The Founder, Sonneborn's character says it out loud: they're not in the burger business, they're in real estate.",
    desk(T("\"We're not in the burger business. We're in real estate.\"\n(The Founder, 2016, paraphrased)", at="Founder", h=380, size=46),
         S("REAL ESTATE", at="real")))
seg("And as long as the rent is tied to sales instead of profit, higher prices will always work for one side of the counter.",
    desk(K("TIED TO", ["Sales ✓", "Profit ✗"], at="tied"),
         S("ONE SIDE WINS", at="always")))
seg("What would change it? If more of McDonald's cut depended on the owners' profit instead of their sales, it would feel every bad price hike too. Right now, it doesn't have to.",
    desk(K("IF RENT WERE TIED TO PROFIT", ["Bad price hike = McDonald's hurts too", "Today: it doesn't"], at="change"),
         S("DOESN'T HAVE TO", at="doesn't", h=110)))
seg("My take? If you want cheaper Big Macs, the fight isn't between you and the person at the register. It's over the slice that comes off the top.",
    desk(P("Big Mac", at="cheaper", label="Your Big Mac", cutout=True),
         T("the slice off the top", at="slice"),
         S("FOLLOW THE RENT", at="top", h=120)))
seg("So the next time the price on that menu board goes up, remember who gets paid first. Not the cook. Not the owner. The landlord.",
    desk(P("McDonald's menu board", at="menu", label="The menu board", broll="fast food menu board"),
         S("LANDLORD PAID FIRST", at="landlord", h=110)))
seg("If this changed how you look at that menu board, subscribe. We follow the money behind the world's biggest companies. And if you want to see what other giants really sell, behind the thing you think they sell, watch this one next.",
    desk(W("WATCH NEXT", at="watch", color="gold"),
         CL("city skyline night timelapse", at="giants", pos=[0, 420])), "city skyline night")

plan = dict(OLD["plan"])
plan["sources"] = OLD["plan"]["sources"] + ["https://www.dir.ca.gov/dlse/Fast-Food-Minimum-Wage-FAQ.htm"]
plan.update({
    "title": "Why McDonald's Got So Expensive (Follow the Rent)",
    "segments": SEG,
    "thumbnail_segment": 1,
    "alt_thumbnail_segment": 32,
})
plan["description"] = plan["description"].split("Chapters:")[0].strip() + "\n\nChapters:\n0:00 Intro\n" + "\n".join(
    f"0:00 {s['chapter']}" for s in SEG if s["chapter"]) + "\n\nSources:\n" + "\n".join(plan["sources"])
out = {"channel": OLD["channel"], "channel_overrides": OLD["channel_overrides"], "research_notes": OLD["research_notes"], "plan": plan}
dest = ROOT / "versions" / "biz_explainers-20261102-desk.json"
dest.write_text(json.dumps(out, indent=1, ensure_ascii=False))
words = sum(len(s["narration"].split()) for s in SEG)
print(f"{len(SEG)} segments, {words} words -> {dest.name}")
