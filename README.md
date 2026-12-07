# 🕌 Zakat & Islamic Finance Tracker

A console application that turns the rules of zakat into clean, object-oriented Python.

![Python](https://img.shields.io/badge/Python-3.x-blue) ![OOP](https://img.shields.io/badge/Paradigm-OOP-green) ![Type](https://img.shields.io/badge/Type-Console%20App-orange)

**908 lines · 11 core classes · 6 custom exceptions**

## The problem

Calculating zakat by hand across cash, jewellery, shares and business stock is slow and error-prone. This tracker values every asset, checks hawl and nisab, and keeps the records.

## The rules encoded

| Rule | Value |
|---|---|
| Zakat rate | 2.5% of each eligible asset's zakatable value |
| Hawl | An asset must be held for 354 days (one lunar year) |
| Silver nisab | 612.36 g |
| Gold nisab | 87.48 g |

Default nisab in the code: Silver 612.36 g × PKR 300 = PKR 183,708 · Gold 87.48 g × PKR 24,000 = PKR 2,099,520

## Features

- Five asset types: cash, gold, silver, stocks and business assets
- Checks hawl and nisab, then calculates zakat due
- Live status line: asset count, total value and zakat due on every menu
- Add, view, edit and delete assets
- Search (by keyword or type) and sort (by value, date or type)
- Yearly report with optional `.txt` export
- Editable gold price, silver price and nisab standard
- Auto-saves to JSON after every change, so data survives restarts

## Menu

```
ZAKAT & ISLAMIC FINANCE TRACKER

1. Add Asset
2. View Assets & Zakat
3. Edit Asset
4. Delete Asset
5. Search & Sort
6. Yearly Report
7. Update Prices & Settings
8. Reset Everything
9. Exit
```

## OOP concepts used

| Concept | Where it shows up |
|---|---|
| Abstraction | `Zakatable` and `Asset` are abstract base classes with `@abstractmethod` contracts |
| Encapsulation | Private fields such as `_amount`, accessed only through validating getters and setters |
| Inheritance | `CashAsset`, `GoldAsset`, `SilverAsset`, `StockAsset` and `BusinessAsset` extend `Asset` |
| Polymorphism | One `calculateZakatableValue` call gives five different valuations |
| Custom exceptions | A `ZakatError` tree separates input, price, asset and file errors |
| Class-level members | `idCounter`, `zakatRate` and `fromDict` classmethod factories |

## Class structure

```
Zakatable (interface, 4 abstract methods)
    └── Asset (abstract: ID, name, date, hawl check, 2.5% rule)
            ├── CashAsset      amount × exchange rate
            ├── GoldAsset      weight × karat ÷ 24 × gold price
            ├── SilverAsset    weight × purity × silver price
            ├── StockAsset     shares × price × zakatable ratio
            └── BusinessAsset  inventory + receivables − liabilities
```

Supporting classes: `ZakatApp` (menus and program flow), `ZakatPayer` (owns the asset list, prices and totals), `MarketPrices` (gold and silver price, nisab standard) and `StorageManager` (saves and loads JSON).

## Polymorphism in action

`Asset` writes the rule once, and each subclass only supplies its own value:

```python
def calculateZakat(self, prices, nisabMet):
    if not self.isZakatDue(nisabMet):
        return 0.0
    return self.calculateZakatableValue(prices) * self.zakatRate
```

`ZakatPayer` never asks which type an asset is:

```python
met = self.isNisabMet()
total = 0.0
for a in self._assets:
    total += a.calculateZakat(self.prices, met)
```

Adding a new asset type means writing one new subclass.

## Error handling

```
ZakatError
├── InvalidInputError
│   └── NegativeValueError
├── UnsupportedAssetError
├── MarketPriceError
└── DataFileError
```

Every setter validates input and raises a specific error before bad data is stored. Input prompts re-ask until the value is valid, and menus catch `ZakatError` and carry on instead of crashing.

## Data storage

Assets are saved to `zakatData.json` through `toDict()` and restored with `Asset.fromDict()`, which reads the type tag and builds the right subclass. A corrupt file raises `DataFileError` and the app starts fresh.

## How to run

1. Install Python 3
2. Download `Final_OOP_Project_day_35.py`
3. Run:

```
python Final_OOP_Project_day_35.py
```

## Known limits

- Gold and silver prices are entered by hand
- Console only, no GUI or web front end
- One owner profile per data file
- Hawl is tracked per asset, not per wealth year
- Liabilities are deducted for business assets only

## Next steps

- Live gold and silver price feed
- GUI or web interface
- pytest suite covering every asset type
- Multiple payers and family profiles
- PDF report export

## Author

**Hayyan Arif**
BS Financial Technology
