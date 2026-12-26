# Ad revenue dam

> **Where does a publisher's ad money leak?** Not in the minimum price. 1.35 million views earned nothing at all.

[![tests](https://github.com/harshpaswanpro/ad-revenue-dam/actions/workflows/ci.yml/badge.svg)](https://github.com/harshpaswanpro/ad-revenue-dam/actions/workflows/ci.yml)

Where does a publisher's ad money leak away, and can it earn more? I studied **567,291 rows** of real ad income from ten websites with one owner, using SQL. The usual fix, a higher minimum price, turned out to be the wrong place to start.

**[Open the live page](https://harshpaswanpro.github.io/ad-revenue-dam/)**: a 3D dam in the mountains. Each gate is a website and the water is its ads. Raise the gates, find the leaks and set off the alarm.

![A tour of the page](assets/tour.gif)

## What it found

June 2019: 19.1 million ad views earned 39,563, or 2.07 for every 1,000 views. The file does not name its currency; the page assumes dollars.

**1. One buyer brings in 73% of the income.** The next brings in 12%. If the biggest one left and nobody filled its space, most of the income would go with it.

![Buyers](assets/buyers.png)

**2. Higher minimum prices barely help.** I chose the best minimums on 1 to 21 June and checked them on 22 to 30 June. Even if buyers would pay 50% more than they did, income did not rise. If they would pay double, it rose by 0.95% at best, and fell by 7.60% if that guess was wrong.

![Minimum prices](assets/minimums.png)

**3. 1.35 million ad views earned nothing.** That is 7% of all views. They may be the publisher's own ads or unsold space, so the first step is to ask. Selling every one at its website's usual price would add 3,878 a month, or 9.8%. That is a ceiling, not a forecast.

**4. A tempting pattern falls apart.** Across the network, ad spaces seen 60 to 80% of the time earn about three times as much as those seen under 20%. Inside single websites the link is mostly weak, and on 3 of 9 it runs the other way.

![Visibility](assets/visibility.png)

**5. A simple alarm catches big drops.** It compares each website with the same weekday in past weeks and with the other nine today. I cut each website's income on each day, one at a time. It caught 99% of 70% drops, 86% of 50% drops and 40% of 30% drops.

## What you can do on the page

- **The river:** turn buyers off and watch the water shrink
- **Raise the gates:** set minimum prices, or let the computer try 100 of them
- **Find the leaks:** see which websites show ads that earn nothing, and what selling some would bring
- **Flood watch:** break a website on any day and see if the alarm rings
- **Two weeks:** split a change in income into more ads and better prices

Every part shows its SQL. It works with a keyboard, on a phone, and with reduced motion turned on. The 3D is plain WebGL with no libraries.

## What this does not show

- **No single bids.** The file has average prices for groups of ads. That hides cheap and dear bids inside each group, so bid-level logs could change the answer on minimum prices.
- **What buyers would really pay is a guess.** I show 10%, 25%, 50% and 100% more. Only a live test can measure it, and buyers may also change how they bid.
- **One month, one owner, 2019.** Other publishers may differ.
- **The alarm's limit was chosen on the same month**, so expect it to do a little worse on new data. It also rang 9 times with nothing broken by me. The file cannot say whether those were real problems.
- Every view count in the file is even, so views may have been doubled before it was published. That would make true prices twice as high, but would not change the shares.

## Run it

```bash
pip install -e ".[dev]"
dam fetch      # downloads the file from Kaggle and checks it
dam run        # writes reports/, assets/ and docs/index.html in about 10 seconds
dam watch      # lists the alarms, and ends with code 2 if one falls on the last day
pytest         # 30 tests, on a small made-up file
```

Or with Docker: `docker build -t dam . && docker run --rm dam`

| Path | What it holds |
|---|---|
| `config.yml` | Every setting |
| `src/dam/queries.sql` | The cleaning and reporting, in DuckDB SQL |
| `src/dam/gates.py`, `study.py` | Minimum prices, chosen on early days and checked on later ones |
| `src/dam/alarm.py` | The daily alarm |
| `src/dam/site.py`, `site.html` | The 3D page |
| `reports/ad_income.xlsx` | An Excel workbook with live formulas |

The tests plant known answers in made-up data and check that the analysis finds them. GitHub runs them on Python 3.11 and 3.13 on each push. The page repeats the price and alarm sums in JavaScript. I compared them with Python on 780 cases and all matched.

## Credit

The data is [Real Time Advertisers Auction](https://www.kaggle.com/datasets/saurav9786/real-time-advertisers-auction), shared on Kaggle by Saurav Anand. Its licence is listed as unknown, so the file is [not stored here](data/README.md).

The code is under the MIT License. This is a personal practice project, not connected to any publisher or ad company.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.
