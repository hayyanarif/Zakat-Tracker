from abc import ABC, abstractmethod
from datetime import date, datetime, timedelta
import json
import os


class ZakatError(Exception):
    pass


class InvalidInputError(ZakatError):
    pass


class NegativeValueError(InvalidInputError):
    pass


class UnsupportedAssetError(ZakatError):
    pass


class MarketPriceError(ZakatError):
    pass


class DataFileError(ZakatError):
    pass


class Zakatable(ABC):
    @abstractmethod
    def calculateZakatableValue(self, prices):
        pass

    @abstractmethod
    def toDict(self):
        pass


class MarketPrices:
    goldNisabGrams = 87.48
    silverNisabGrams = 612.36

    def __init__(self, goldPrice=24000.0, silverPrice=300.0, nisabMode="auto"):
        self.currency = "PKR"
        self.setGoldPrice(goldPrice)
        self.setSilverPrice(silverPrice)
        self.setNisabMode(nisabMode)

    def getGoldPrice(self):
        return self._goldPrice

    def setGoldPrice(self, value):
        if value <= 0:
            raise MarketPriceError("Gold price must be greater than zero.")
        self._goldPrice = float(value)

    def getSilverPrice(self):
        return self._silverPrice

    def setSilverPrice(self, value):
        if value <= 0:
            raise MarketPriceError("Silver price must be greater than zero.")
        self._silverPrice = float(value)

    def getNisabMode(self):
        return self._nisabMode

    def setNisabMode(self, mode):
        m = mode.strip().lower()
        if m not in ("auto", "gold", "silver"):
            raise InvalidInputError("Nisab mode must be auto, gold, or silver.")
        self._nisabMode = m

    def getGoldNisab(self):
        return self.goldNisabGrams * self._goldPrice

    def getSilverNisab(self):
        return self.silverNisabGrams * self._silverPrice

    def getApplicableNisab(self, assets):
        if self._nisabMode == "gold":
            return self.getGoldNisab(), "Gold (87.48g)"
        if self._nisabMode == "silver":
            return self.getSilverNisab(), "Silver (612.36g)"

        hasOnlyGold = len(assets) > 0 and all(a.getType() == "Gold" for a in assets)
        if hasOnlyGold:
            return self.getGoldNisab(), "Gold Only (87.48g / 7.5 tolas)"
        return self.getSilverNisab(), "Silver / Mixed (612.36g / 52.5 tolas)"

    def toDict(self):
        return {
            "goldPrice": self._goldPrice,
            "silverPrice": self._silverPrice,
            "nisabMode": self._nisabMode
        }

    @classmethod
    def fromDict(cls, data):
        return cls(
            goldPrice=data.get("goldPrice", 24000.0),
            silverPrice=data.get("silverPrice", 300.0),
            nisabMode=data.get("nisabMode", "auto")
        )


class Liability:
    idCounter = 1

    def __init__(self, description, amount, liabilityId=None):
        if liabilityId:
            self._liabilityId = liabilityId
            if liabilityId.startswith("L") and liabilityId[1:].isdigit():
                num = int(liabilityId[1:]) + 1
                if num > Liability.idCounter:
                    Liability.idCounter = num
        else:
            self._liabilityId = f"L{Liability.idCounter:03d}"
            Liability.idCounter += 1

        self.setDescription(description)
        self.setAmount(amount)

    def getId(self):
        return self._liabilityId

    def getDescription(self):
        return self._description

    def setDescription(self, text):
        cleaned = text.strip()
        if not cleaned:
            raise InvalidInputError("Liability description cannot be empty.")
        self._description = cleaned

    def getAmount(self):
        return self._amount

    def setAmount(self, value):
        if value < 0:
            raise NegativeValueError("Liability amount cannot be negative.")
        self._amount = float(value)

    def toDict(self):
        return {
            "liabilityId": self._liabilityId,
            "description": self._description,
            "amount": self._amount
        }

    @classmethod
    def fromDict(cls, data):
        return cls(data["description"], data["amount"], data["liabilityId"])


class Asset(Zakatable, ABC):
    idCounter = 1

    def __init__(self, name, acqDate, assetId=None):
        if assetId:
            self._assetId = assetId
            if assetId.startswith("A") and assetId[1:].isdigit():
                num = int(assetId[1:]) + 1
                if num > Asset.idCounter:
                    Asset.idCounter = num
        else:
            self._assetId = f"A{Asset.idCounter:03d}"
            Asset.idCounter += 1

        self.setName(name)
        self.setAcqDate(acqDate)

    def getAssetId(self):
        return self._assetId

    def getName(self):
        return self._name

    def setName(self, name):
        cleaned = name.strip()
        if not cleaned:
            raise InvalidInputError("Asset name cannot be empty.")
        self._name = cleaned

    def getAcqDate(self):
        return self._acqDate

    def setAcqDate(self, acqDate):
        if acqDate > date.today():
            raise InvalidInputError("Acquisition date cannot be in the future.")
        self._acqDate = acqDate

    @abstractmethod
    def getType(self):
        pass

    @abstractmethod
    def getDetails(self):
        pass

    def baseDict(self):
        return {
            "assetId": self._assetId,
            "type": self.getType(),
            "name": self._name,
            "acqDate": self._acqDate.strftime("%Y/%m/%d")
        }

    @classmethod
    def fromDict(cls, data):
        t = data.get("type")
        if t == "Cash":
            return CashAsset.fromDict(data)
        elif t == "Gold":
            return GoldAsset.fromDict(data)
        elif t == "Silver":
            return SilverAsset.fromDict(data)
        elif t == "Stock":
            return StockAsset.fromDict(data)
        elif t == "Business":
            return BusinessAsset.fromDict(data)
        else:
            raise UnsupportedAssetError(f"Unknown asset type: {t}")


class CashAsset(Asset):
    def __init__(self, name, acqDate, amount, currency="PKR", exchangeRate=1.0, assetId=None):
        super().__init__(name, acqDate, assetId)
        self.setAmount(amount)
        self.currency = currency.strip().upper()
        self.setExchangeRate(exchangeRate)

    def getType(self):
        return "Cash"

    def getAmount(self):
        return self._amount

    def setAmount(self, value):
        if value < 0:
            raise NegativeValueError("Cash amount cannot be negative.")
        self._amount = float(value)

    def getExchangeRate(self):
        return self._exchangeRate

    def setExchangeRate(self, value):
        if value <= 0:
            raise InvalidInputError("Exchange rate must be greater than zero.")
        self._exchangeRate = float(value)

    def calculateZakatableValue(self, prices):
        return self._amount * self._exchangeRate

    def getDetails(self):
        if self._exchangeRate == 1.0:
            return f"{self.currency} {self._amount:,.2f}"
        return f"{self.currency} {self._amount:,.2f} (rate {self._exchangeRate:,.2f})"

    def toDict(self):
        d = self.baseDict()
        d["amount"] = self._amount
        d["currency"] = self.currency
        d["exchangeRate"] = self._exchangeRate
        return d

    @classmethod
    def fromDict(cls, data):
        d = datetime.strptime(data["acqDate"], "%Y/%m/%d").date()
        return cls(
            data["name"],
            d,
            data["amount"],
            data.get("currency", "PKR"),
            data.get("exchangeRate", 1.0),
            data["assetId"]
        )


class GoldAsset(Asset):
    def __init__(self, name, acqDate, weightGrams, karat=24, assetId=None):
        super().__init__(name, acqDate, assetId)
        self.setWeight(weightGrams)
        self.setKarat(karat)

    def getType(self):
        return "Gold"

    def getWeight(self):
        return self._weightGrams

    def setWeight(self, value):
        if value <= 0:
            raise NegativeValueError("Gold weight must be greater than zero.")
        self._weightGrams = float(value)

    def getKarat(self):
        return self._karat

    def setKarat(self, value):
        if not (1 <= int(value) <= 24):
            raise InvalidInputError("Karat must be between 1 and 24.")
        self._karat = int(value)

    def pureGoldGrams(self):
        return self._weightGrams * (self._karat / 24.0)

    def calculateZakatableValue(self, prices):
        return self.pureGoldGrams() * prices.getGoldPrice()

    def getDetails(self):
        return f"{self._weightGrams:.2f}g {self._karat}K (pure {self.pureGoldGrams():.2f}g)"

    def toDict(self):
        d = self.baseDict()
        d["weightGrams"] = self._weightGrams
        d["karat"] = self._karat
        return d

    @classmethod
    def fromDict(cls, data):
        d = datetime.strptime(data["acqDate"], "%Y/%m/%d").date()
        return cls(data["name"], d, data["weightGrams"], data.get("karat", 24), data["assetId"])


class SilverAsset(Asset):
    def __init__(self, name, acqDate, weightGrams, purity=99.9, assetId=None):
        super().__init__(name, acqDate, assetId)
        self.setWeight(weightGrams)
        self.setPurity(purity)

    def getType(self):
        return "Silver"

    def getWeight(self):
        return self._weightGrams

    def setWeight(self, value):
        if value <= 0:
            raise NegativeValueError("Silver weight must be greater than zero.")
        self._weightGrams = float(value)

    def getPurity(self):
        return self._purity

    def setPurity(self, value):
        if not (0 < value <= 100):
            raise InvalidInputError("Purity must be between 0 and 100.")
        self._purity = float(value)

    def pureSilverGrams(self):
        return self._weightGrams * (self._purity / 100.0)

    def calculateZakatableValue(self, prices):
        return self.pureSilverGrams() * prices.getSilverPrice()

    def getDetails(self):
        return f"{self._weightGrams:.2f}g ({self._purity:.1f}%)"

    def toDict(self):
        d = self.baseDict()
        d["weightGrams"] = self._weightGrams
        d["purity"] = self._purity
        return d

    @classmethod
    def fromDict(cls, data):
        d = datetime.strptime(data["acqDate"], "%Y/%m/%d").date()
        return cls(data["name"], d, data["weightGrams"], data.get("purity", 99.9), data["assetId"])


class StockAsset(Asset):
    def __init__(self, name, acqDate, shares, pricePerShare, zakatableRatio=1.0, assetId=None):
        super().__init__(name, acqDate, assetId)
        self.setShares(shares)
        self.setPricePerShare(pricePerShare)
        self.setZakatableRatio(zakatableRatio)

    def getType(self):
        return "Stock"

    def getShares(self):
        return self._shares

    def setShares(self, value):
        if value <= 0:
            raise NegativeValueError("Shares must be greater than zero.")
        self._shares = float(value)

    def getPricePerShare(self):
        return self._pricePerShare

    def setPricePerShare(self, value):
        if value < 0:
            raise NegativeValueError("Share price cannot be negative.")
        self._pricePerShare = float(value)

    def getZakatableRatio(self):
        return self._zakatableRatio

    def setZakatableRatio(self, value):
        if not (0 < value <= 1.0):
            raise InvalidInputError("Zakatable ratio must be between 0.01 and 1.0.")
        self._zakatableRatio = float(value)

    def calculateZakatableValue(self, prices):
        return self._shares * self._pricePerShare * self._zakatableRatio

    def getDetails(self):
        pct = int(self._zakatableRatio * 100)
        return f"{self._shares:g} @ PKR {self._pricePerShare:,.2f} ({pct}%)"

    def toDict(self):
        d = self.baseDict()
        d["shares"] = self._shares
        d["pricePerShare"] = self._pricePerShare
        d["zakatableRatio"] = self._zakatableRatio
        return d

    @classmethod
    def fromDict(cls, data):
        d = datetime.strptime(data["acqDate"], "%Y/%m/%d").date()
        return cls(
            data["name"],
            d,
            data["shares"],
            data["pricePerShare"],
            data.get("zakatableRatio", 1.0),
            data["assetId"]
        )


class BusinessAsset(Asset):
    def __init__(self, name, acqDate, inventoryValue, receivables=0.0, assetId=None):
        super().__init__(name, acqDate, assetId)
        self.setInventoryValue(inventoryValue)
        self.setReceivables(receivables)

    def getType(self):
        return "Business"

    def getInventoryValue(self):
        return self._inventoryValue

    def setInventoryValue(self, value):
        if value < 0:
            raise NegativeValueError("Inventory value cannot be negative.")
        self._inventoryValue = float(value)

    def getReceivables(self):
        return self._receivables

    def setReceivables(self, value):
        if value < 0:
            raise NegativeValueError("Receivables cannot be negative.")
        self._receivables = float(value)

    def calculateZakatableValue(self, prices):
        return self._inventoryValue + self._receivables

    def getDetails(self):
        return f"Inv {self._inventoryValue:,.0f}, Recv {self._receivables:,.0f}"

    def toDict(self):
        d = self.baseDict()
        d["inventoryValue"] = self._inventoryValue
        d["receivables"] = self._receivables
        return d

    @classmethod
    def fromDict(cls, data):
        d = datetime.strptime(data["acqDate"], "%Y/%m/%d").date()
        return cls(
            data["name"],
            d,
            data["inventoryValue"],
            data.get("receivables", 0.0),
            data["assetId"]
        )


class ZakatPayer:
    lunarYearDays = 354
    zakatRate = 0.025

    def __init__(self, ownerName="User", prices=None, hawlStartDate=None):
        self.ownerName = ownerName
        self.prices = prices if prices else MarketPrices()
        self._hawlStartDate = hawlStartDate if hawlStartDate else (date.today() - timedelta(days=354))
        self._assets = []
        self._liabilities = []

    def getHawlStartDate(self):
        return self._hawlStartDate

    def setHawlStartDate(self, d):
        if d > date.today():
            raise InvalidInputError("Hawl start date cannot be in the future.")
        self._hawlStartDate = d

    def hawlDaysPassed(self):
        return (date.today() - self._hawlStartDate).days

    def isHawlComplete(self):
        return self.hawlDaysPassed() >= self.lunarYearDays

    def getAssets(self):
        return list(self._assets)

    def addAsset(self, asset):
        self._assets.append(asset)

    def findAsset(self, assetId):
        target = assetId.strip().upper()
        for a in self._assets:
            if a.getAssetId().upper() == target:
                return a
        return None

    def deleteAsset(self, assetId):
        asset = self.findAsset(assetId)
        if asset:
            self._assets.remove(asset)
            return True
        return False

    def getLiabilities(self):
        return list(self._liabilities)

    def addLiability(self, liability):
        self._liabilities.append(liability)

    def deleteLiability(self, liabilityId):
        target = liabilityId.strip().upper()
        for l in self._liabilities:
            if l.getId().upper() == target:
                self._liabilities.remove(l)
                return True
        return False

    def searchAssets(self, keyword="", assetType=""):
        result = self._assets
        if assetType:
            t = assetType.strip().lower()
            result = [a for a in result if a.getType().lower() == t]
        if keyword:
            k = keyword.strip().lower()
            result = [a for a in result if k in a.getName().lower() or k in a.getAssetId().lower()]
        return result

    def sortAssets(self, by="value"):
        if by == "value":
            return sorted(self._assets, key=lambda a: a.calculateZakatableValue(self.prices), reverse=True)
        elif by == "date":
            return sorted(self._assets, key=lambda a: a.getAcqDate())
        elif by == "type":
            return sorted(self._assets, key=lambda a: (a.getType(), a.getName().lower()))
        raise InvalidInputError("Invalid sort option.")

    def totalAssetsValue(self):
        total = 0.0
        for a in self._assets:
            total += a.calculateZakatableValue(self.prices)
        return total

    def totalLiabilitiesValue(self):
        total = 0.0
        for l in self._liabilities:
            total += l.getAmount()
        return total

    def netZakatableWealth(self):
        return max(0.0, self.totalAssetsValue() - self.totalLiabilitiesValue())

    def getNisabInfo(self):
        return self.prices.getApplicableNisab(self._assets)

    def isNisabMet(self):
        nisabVal, label = self.getNisabInfo()
        return self.netZakatableWealth() >= nisabVal

    def isZakatDue(self):
        return self.isHawlComplete() and self.isNisabMet()

    def totalZakatDue(self):
        if not self.isZakatDue():
            return 0.0
        return self.netZakatableWealth() * self.zakatRate

    def generateReport(self):
        nisabVal, nisabLabel = self.getNisabInfo()
        hawlOk = self.isHawlComplete()
        nisabOk = self.isNisabMet()

        lines = []
        lines.append(f"\nANNUAL ZAKAT REPORT ({date.today().year})")
        lines.append(f"Owner: {self.ownerName} | Date: {date.today().strftime('%Y/%m/%d')} | Currency: PKR")
        lines.append(f"Hawl Start: {self._hawlStartDate.strftime('%Y/%m/%d')} ({self.hawlDaysPassed()}d / 354d) -> {'Complete' if hawlOk else 'Not Complete'}")
        lines.append(f"Gold 24K: PKR {self.prices.getGoldPrice():,.2f}/g | Silver: PKR {self.prices.getSilverPrice():,.2f}/g")
        lines.append(f"Applicable Nisab: {nisabLabel} = PKR {nisabVal:,.2f}\n")

        lines.append("ASSETS:")
        lines.append(f"{'ID':<6} {'Type':<10} {'Name':<18} {'Acquired':<11} {'Details':<28} {'Value (PKR)':>14}")
        if not self._assets:
            lines.append("No assets recorded.")
        else:
            for a in self._assets:
                val = a.calculateZakatableValue(self.prices)
                lines.append(
                    f"{a.getAssetId():<6} {a.getType():<10} {a.getName()[:18]:<18} "
                    f"{a.getAcqDate().strftime('%Y/%m/%d'):<11} {a.getDetails()[:28]:<28} {val:>14,.2f}"
                )

        lines.append("\nDEDUCTIBLE DEBTS / LIABILITIES:")
        if not self._liabilities:
            lines.append("No liabilities recorded.")
        else:
            for l in self._liabilities:
                lines.append(f"{l.getId():<6} {l.getDescription()[:45]:<45} PKR {l.getAmount():>14,.2f}")

        lines.append("")
        lines.append(f"Total Assets:           PKR {self.totalAssetsValue():,.2f}")
        lines.append(f"Less Immediate Debts:   PKR {self.totalLiabilitiesValue():,.2f}")
        lines.append(f"Net Zakatable Wealth:   PKR {self.netZakatableWealth():,.2f}")
        lines.append(f"Nisab Status:           {'MET' if nisabOk else 'NOT MET'}")
        lines.append(f"Hawl Status:            {'COMPLETE' if hawlOk else 'INCOMPLETE'}")
        lines.append(f"TOTAL ZAKAT DUE (2.5%): PKR {self.totalZakatDue():,.2f}\n")
        return "\n".join(lines)


class StorageManager:
    def __init__(self, filename="zakatData.json"):
        self.filename = filename

    def save(self, payer):
        data = {
            "ownerName": payer.ownerName,
            "hawlStartDate": payer.getHawlStartDate().strftime("%Y/%m/%d"),
            "prices": payer.prices.toDict(),
            "assets": [a.toDict() for a in payer.getAssets()],
            "liabilities": [l.toDict() for l in payer.getLiabilities()]
        }
        try:
            with open(self.filename, "w", encoding="utf8") as f:
                json.dump(data, f, indent=4)
        except OSError as e:
            raise DataFileError(f"Could not save file: {e}")

    def load(self):
        if not os.path.exists(self.filename):
            return ZakatPayer()
        try:
            with open(self.filename, "r", encoding="utf8") as f:
                data = json.load(f)
            prices = MarketPrices.fromDict(data.get("prices", {}))
            hawlStr = data.get("hawlStartDate")
            hawlDate = datetime.strptime(hawlStr, "%Y/%m/%d").date() if hawlStr else None
            payer = ZakatPayer(data.get("ownerName", "User"), prices, hawlDate)
            for item in data.get("assets", []):
                payer.addAsset(Asset.fromDict(item))
            for item in data.get("liabilities", []):
                payer.addLiability(Liability.fromDict(item))
            return payer
        except Exception as e:
            raise DataFileError(f"Data file is corrupted ({e}). Starting fresh.")

    def reset(self):
        if os.path.exists(self.filename):
            try:
                os.remove(self.filename)
            except OSError as e:
                raise DataFileError(f"Could not delete file: {e}")


class ZakatApp:
    def __init__(self):
        self.storage = StorageManager()
        try:
            self.payer = self.storage.load()
            if len(self.payer.getAssets()) > 0 or len(self.payer.getLiabilities()) > 0:
                print(f"Loaded {len(self.payer.getAssets())} asset(s) and {len(self.payer.getLiabilities())} debt(s).")
        except DataFileError as e:
            print(e)
            self.payer = ZakatPayer()

    def pause(self):
        input("\nPress Enter to go back to menu...")

    def autoSave(self):
        try:
            self.storage.save(self.payer)
        except DataFileError as e:
            print(e)

    def getFloat(self, prompt, allowZero=True, default=None):
        while True:
            extra = f" [{default}]" if default is not None else ""
            raw = input(f"{prompt}{extra}: ").strip()
            if not raw and default is not None:
                return default
            try:
                val = float(raw)
                if val < 0 or (not allowZero and val == 0):
                    print("Enter a valid positive number.")
                    continue
                return val
            except ValueError:
                print("Invalid number, try again.")

    def getInt(self, prompt, low, high, default=None):
        while True:
            extra = f" [{default}]" if default is not None else ""
            raw = input(f"{prompt}{extra}: ").strip()
            if not raw and default is not None:
                return default
            try:
                val = int(raw)
                if not (low <= val <= high):
                    print(f"Enter a number between {low} and {high}.")
                    continue
                return val
            except ValueError:
                print("Invalid integer, try again.")

    def getDate(self, prompt, default=None):
        while True:
            hint = default.strftime("%Y/%m/%d") if default else "YYYY/MM/DD"
            raw = input(f"{prompt} ({hint}): ").strip()
            if not raw and default is not None:
                return default
            try:
                d = datetime.strptime(raw, "%Y/%m/%d").date()
                if d > date.today():
                    print("Date cannot be in the future.")
                    continue
                return d
            except ValueError:
                print("Use format YYYY/MM/DD (example: 2025/01/15).")

    def getText(self, prompt, default=None):
        while True:
            extra = f" [{default}]" if default is not None else ""
            raw = input(f"{prompt}{extra}: ").strip()
            if not raw and default is not None:
                return default
            if raw:
                return raw
            print("Cannot be empty.")

    def addAssetMenu(self):
        print("\nAdd Asset: 1.Cash  2.Gold  3.Silver  4.Stock  5.Business Inventory")
        choice = input("Category (1 to 5): ").strip()
        try:
            if choice not in ("1", "2", "3", "4", "5"):
                raise UnsupportedAssetError("Invalid category.")

            name = self.getText("Asset name")
            acqDate = self.getDate("Acquisition date", default=date.today())

            if choice == "1":
                print("(Include cash in hand, bank balance, or strong loans owed to you)")
                amt = self.getFloat("Amount")
                cur = self.getText("Currency", default="PKR").upper()
                rate = 1.0
                if cur != "PKR":
                    rate = self.getFloat(f"Exchange rate (1 {cur} in PKR)", allowZero=False)
                asset = CashAsset(name, acqDate, amt, cur, rate)
            elif choice == "2":
                print("(Enter gold weight only, excluding stones/gems; 1 tola = 11.664g)")
                w = self.getFloat("Weight in grams", allowZero=False)
                k = self.getInt("Karat (1 to 24)", 1, 24, default=24)
                asset = GoldAsset(name, acqDate, w, k)
            elif choice == "3":
                print("(Enter silver weight only; 1 tola = 11.664g)")
                w = self.getFloat("Weight in grams", allowZero=False)
                p = self.getFloat("Purity %", allowZero=False, default=99.9)
                asset = SilverAsset(name, acqDate, w, p)
            elif choice == "4":
                s = self.getFloat("Number of shares", allowZero=False)
                p = self.getFloat("Current price per share (PKR)")
                r = self.getFloat("Zakatable ratio (1.0 for trading, 0.25 for long term)", allowZero=False, default=1.0)
                asset = StockAsset(name, acqDate, s, p, r)
            else:
                print("(Enter goods for sale at current market value, not fixed assets like shop/equipment)")
                inv = self.getFloat("Inventory market value (PKR)")
                rec = self.getFloat("Business receivables (PKR)", default=0.0)
                asset = BusinessAsset(name, acqDate, inv, rec)

            self.payer.addAsset(asset)
            self.autoSave()

            val = asset.calculateZakatableValue(self.payer.prices)
            print("\nAsset Saved:")
            print(f"  ID: {asset.getAssetId()} | Type: {asset.getType()} | Name: {asset.getName()}")
            print(f"  Details: {asset.getDetails()} | Value: PKR {val:,.2f}")
        except ZakatError as e:
            print(f"Error: {e}")
        self.pause()

    def manageDebtsMenu(self):
        print("\nDeductible Debts & Liabilities (Short term personal or business debts due now)")
        debts = self.payer.getLiabilities()
        if not debts:
            print("No debts recorded.")
        else:
            for l in debts:
                print(f"  {l.getId():<6} {l.getDescription():<30} PKR {l.getAmount():,.2f}")

        print("\n1. Add Debt   2. Delete Debt   3. Back")
        c = input("Choice: ").strip()
        try:
            if c == "1":
                desc = self.getText("Debt description (e.g., Loan, Unpaid bills)")
                amt = self.getFloat("Amount (PKR)")
                self.payer.addLiability(Liability(desc, amt))
                self.autoSave()
                print("Debt added.")
            elif c == "2":
                lid = input("Enter Liability ID to delete (e.g., L001): ").strip()
                if self.payer.deleteLiability(lid):
                    self.autoSave()
                    print("Debt deleted.")
                else:
                    print("Liability ID not found.")
        except ZakatError as e:
            print(f"Error: {e}")
        self.pause()

    def showAssets(self, items=None, title="All Assets & Zakat", wait=True):
        assets = self.payer.getAssets() if items is None else items
        nisabVal, nisabLabel = self.payer.getNisabInfo()

        print(f"\n{title} ({len(assets)})")
        if not assets:
            print("No assets found.")
        else:
            print(f"{'ID':<6} {'Type':<9} {'Name':<16} {'Acquired':<11} {'Details':<28} {'Value (PKR)':>14}")
            for a in assets:
                val = a.calculateZakatableValue(self.payer.prices)
                print(
                    f"{a.getAssetId():<6} {a.getType():<9} {a.getName()[:16]:<16} "
                    f"{a.getAcqDate().strftime('%Y/%m/%d'):<11} {a.getDetails()[:28]:<28} {val:>14,.2f}"
                )

        hawlStatus = "Complete" if self.payer.isHawlComplete() else f"{self.payer.hawlDaysPassed()}d/354d"
        print(f"\nTotal Assets: PKR {self.payer.totalAssetsValue():,.2f} | Debts: PKR {self.payer.totalLiabilitiesValue():,.2f} | Net Wealth: PKR {self.payer.netZakatableWealth():,.2f}")
        print(f"Nisab ({nisabLabel}): PKR {nisabVal:,.2f} | Hawl: {hawlStatus} | Zakat Due: PKR {self.payer.totalZakatDue():,.2f}")
        if wait:
            self.pause()

    def editAssetMenu(self):
        self.showAssets(wait=False)
        if not self.payer.getAssets():
            self.pause()
            return
        aid = input("\nEnter Asset ID to edit: ").strip()
        asset = self.payer.findAsset(aid)
        if not asset:
            print("Asset not found.")
            self.pause()
            return

        print("Press Enter to keep current value.")
        try:
            asset.setName(self.getText("Name", default=asset.getName()))
            asset.setAcqDate(self.getDate("Acquisition date", default=asset.getAcqDate()))

            if isinstance(asset, CashAsset):
                asset.setAmount(self.getFloat("Amount", default=asset.getAmount()))
                asset.currency = self.getText("Currency", default=asset.currency).upper()
                if asset.currency == "PKR":
                    asset.setExchangeRate(1.0)
                else:
                    asset.setExchangeRate(self.getFloat(f"Exchange rate (1 {asset.currency} in PKR)", allowZero=False, default=asset.getExchangeRate()))
            elif isinstance(asset, GoldAsset):
                asset.setWeight(self.getFloat("Weight (g)", allowZero=False, default=asset.getWeight()))
                asset.setKarat(self.getInt("Karat", 1, 24, default=asset.getKarat()))
            elif isinstance(asset, SilverAsset):
                asset.setWeight(self.getFloat("Weight (g)", allowZero=False, default=asset.getWeight()))
                asset.setPurity(self.getFloat("Purity %", allowZero=False, default=asset.getPurity()))
            elif isinstance(asset, StockAsset):
                asset.setShares(self.getFloat("Shares", allowZero=False, default=asset.getShares()))
                asset.setPricePerShare(self.getFloat("Price per share (PKR)", default=asset.getPricePerShare()))
                asset.setZakatableRatio(self.getFloat("Zakatable ratio", allowZero=False, default=asset.getZakatableRatio()))
            elif isinstance(asset, BusinessAsset):
                asset.setInventoryValue(self.getFloat("Inventory (PKR)", default=asset.getInventoryValue()))
                asset.setReceivables(self.getFloat("Receivables (PKR)", default=asset.getReceivables()))

            self.autoSave()
            print(f"Updated {asset.getAssetId()} ({asset.getName()}) -> {asset.getDetails()}")
        except ZakatError as e:
            print(f"Error: {e}")
        self.pause()

    def deleteAssetMenu(self):
        self.showAssets(wait=False)
        if not self.payer.getAssets():
            self.pause()
            return
        aid = input("\nEnter Asset ID to delete: ").strip()
        if self.payer.deleteAsset(aid):
            self.autoSave()
            print(f"Asset {aid.upper()} deleted.")
        else:
            print("Asset not found.")
        self.pause()

    def searchSortMenu(self):
        print("\nSearch & Sort")
        print("1. Search by keyword or type")
        print("2. Sort by Value (High to Low)")
        print("3. Sort by Date (Oldest First)")
        print("4. Sort by Asset Type")
        c = input("Enter choice (1 to 4): ").strip()
        if c == "1":
            kw = input("Keyword (press Enter for all): ").strip()
            t = input("Type Cash/Gold/Silver/Stock/Business (press Enter for all): ").strip()
            results = self.payer.searchAssets(kw, t)
            self.showAssets(results, "Search Results", wait=True)
        elif c == "2":
            self.showAssets(self.payer.sortAssets("value"), "Sorted by Value", wait=True)
        elif c == "3":
            self.showAssets(self.payer.sortAssets("date"), "Sorted by Date", wait=True)
        elif c == "4":
            self.showAssets(self.payer.sortAssets("type"), "Sorted by Type", wait=True)
        else:
            print("Invalid choice.")
            self.pause()

    def settingsMenu(self):
        p = self.payer.prices
        print(f"\nOwner: {self.payer.ownerName} | Currency: PKR")
        print(f"Hawl Start Date: {self.payer.getHawlStartDate().strftime('%Y/%m/%d')} ({self.payer.hawlDaysPassed()}d / 354d)")
        print(f"Gold 24K: PKR {p.getGoldPrice():,.2f}/g | Silver: PKR {p.getSilverPrice():,.2f}/g | Nisab Mode: {p.getNisabMode()}")
        try:
            self.payer.ownerName = self.getText("Owner name", default=self.payer.ownerName)
            self.payer.setHawlStartDate(self.getDate("Zakat year (Hawl) start date", default=self.payer.getHawlStartDate()))
            p.setGoldPrice(self.getFloat("Gold 24K price per gram (PKR)", allowZero=False, default=p.getGoldPrice()))
            p.setSilverPrice(self.getFloat("Silver price per gram (PKR)", allowZero=False, default=p.getSilverPrice()))
            p.setNisabMode(self.getText("Nisab mode (auto / gold / silver)", default=p.getNisabMode()))
            self.autoSave()
            print("Settings saved.")
        except ZakatError as e:
            print(f"Error: {e}")
        self.pause()

    def reportMenu(self):
        rep = self.payer.generateReport()
        print(rep)
        ans = input("Save report to txt file? (y/n): ").strip().lower()
        if ans == "y":
            fname = f"zakatReport{date.today().strftime('%Y%m%d')}.txt"
            try:
                with open(fname, "w", encoding="utf8") as f:
                    f.write(rep)
                print(f"Saved to {fname}.")
            except OSError as e:
                print(f"Could not save report: {e}")
        self.pause()

    def resetAllMenu(self):
        ans = input("\nAre you sure you want to reset everything? All assets, debts, and settings will be lost (y/n): ").strip().lower()
        if ans == "y":
            try:
                self.storage.reset()
                Asset.idCounter = 1
                Liability.idCounter = 1
                self.payer = ZakatPayer()
                print("Everything has been reset.")
            except DataFileError as e:
                print(f"Error: {e}")
        else:
            print("Reset cancelled.")
        self.pause()

    def run(self):
        while True:
            count = len(self.payer.getAssets())
            netVal = self.payer.netZakatableWealth()
            zakatDue = self.payer.totalZakatDue()

            print("\nZAKAT & ISLAMIC FINANCE TRACKER")
            print(f"Status: {count} asset(s) | Net Wealth: PKR {netVal:,.2f} | Zakat Due: PKR {zakatDue:,.2f}")
            print("1. Add Asset")
            print("2. View Assets & Zakat")
            print("3. Edit Asset")
            print("4. Delete Asset")
            print("5. Manage Deductible Debts")
            print("6. Search & Sort")
            print("7. Yearly Report")
            print("8. Update Prices, Hawl Date & Settings")
            print("9. Reset Everything")
            print("10. Exit")

            choice = input("Enter choice (1 to 10): ").strip()
            if choice == "1":
                self.addAssetMenu()
            elif choice == "2":
                self.showAssets(wait=True)
            elif choice == "3":
                self.editAssetMenu()
            elif choice == "4":
                self.deleteAssetMenu()
            elif choice == "5":
                self.manageDebtsMenu()
            elif choice == "6":
                self.searchSortMenu()
            elif choice == "7":
                self.reportMenu()
            elif choice == "8":
                self.settingsMenu()
            elif choice == "9":
                self.resetAllMenu()
            elif choice == "10":
                self.autoSave()
                print("Saved. Goodbye.")
                break
            else:
                print("Invalid choice, enter 1 to 10.")
                self.pause()


if __name__ == "__main__":
    app = ZakatApp()
    app.run()