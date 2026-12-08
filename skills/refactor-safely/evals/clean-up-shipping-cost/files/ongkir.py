"""Shipping cost (ongkir) for checkout. All amounts in rupiah."""


def shipping_cost(weight_g, region, member_level=None, express=False, coupon=None):
    # region is one of jawa, sumatra, kalimantan, sulawesi, papua
    cost = 0
    if region == "jawa":
        if weight_g <= 1000:
            cost = 9000
        else:
            if weight_g < 5000:
                cost = 9000 + ((weight_g - 1000) // 1000) * 4000
            else:
                cost = 9000 + 16000 + ((weight_g - 5000) // 1000) * 3000
    elif region == "sumatra" or region == "kalimantan":
        if weight_g <= 1000:
            cost = 15000
        else:
            extra = weight_g - 1000
            kg = extra // 1000
            if extra % 1000 != 0:
                kg = kg + 1
            cost = 15000 + kg * 7000
    elif region == "sulawesi":
        if weight_g <= 1000:
            cost = 18000
        else:
            extra = weight_g - 1000
            kg = extra // 1000
            if extra % 1000 != 0:
                kg = kg + 1
            cost = 18000 + kg * 8000
    elif region == "papua":
        if weight_g <= 1000:
            cost = 35000
        else:
            extra = weight_g - 1000
            kg = extra // 1000
            if extra % 1000 != 0:
                kg = kg + 1
            cost = 35000 + kg * 15000
    else:
        raise ValueError("unknown region: " + str(region))
    if express == True:
        if region == "jawa":
            cost = cost * 2
        else:
            cost = int(cost * 1.5)
    if member_level == "gold":
        cost = cost - cost * 20 // 100
    elif member_level == "silver":
        cost = cost - cost * 10 / 100
    if coupon != None:
        if coupon == "GRATISONGKIR":
            if weight_g < 3000:
                if region == "jawa":
                    cost = 0
    if cost < 0:
        cost = 0
    return cost
