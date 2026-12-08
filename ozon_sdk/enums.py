"""Common enum constants mirrored from the Go SDK's enum package."""
from enum import Enum

class StringEnum(str, Enum):
    def __str__(self):
        return self.value

class CurrencyCode(StringEnum):
    RUB="RUB"; EUR="EUR"; USD="USD"; CNY="CNY"; BYN="BYN"; KZT="KZT"; KGS="KGS"

class DimensionUnit(StringEnum):
    MM="mm"; CM="cm"; IN="in"

class LanguageCode(StringEnum):
    DEFAULT="DEFAULT"; RU="RU"; EN="EN"; TR="TR"; ZH_HANS="ZH_HANS"

class Vat(StringEnum):
    VAT_0="0"; VAT_005="0.05"; VAT_007="0.07"; VAT_01="0.1"; VAT_02="0.2"; VAT_022="0.22"

class WeightUnit(StringEnum):
    G="g"; KG="kg"; LB="lb"
