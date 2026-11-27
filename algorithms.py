
import secrets


def generate_otp(length=4):
    if length < 1:
        raise ValueError("OTP length must be at least 1")

    otp = ""
    for _ in range(length):
        otp += secrets.choice("0123456789")
    return otp


def merge_sort(values, key=lambda value: value, reverse=False):
    values = list(values)
    if len(values) <= 1:
        return values

    middle = len(values) // 2
    left = merge_sort(values[:middle], key, reverse)
    right = merge_sort(values[middle:], key, reverse)
    result = []
    left_index = 0
    right_index = 0

    while left_index < len(left) and right_index < len(right):
        left_value = key(left[left_index])
        right_value = key(right[right_index])
        take_left = left_value >= right_value if reverse else left_value <= right_value

        if take_left:
            result.append(left[left_index])
            left_index += 1
        else:
            result.append(right[right_index])
            right_index += 1

    result.extend(left[left_index:])
    result.extend(right[right_index:])
    return result


def filter_properties(properties, location="", max_price=None,
                      property_type="", bedrooms=None, purpose=""):
    matches = []
    location = location.lower().strip()
    property_type = property_type.lower().strip()
    purpose = purpose.lower().strip()

    for property_item in properties:
        if location:
            property_location = f"{property_item.location} {property_item.address}".lower()
            if location not in property_location:
                continue
        if property_type and property_item.property_type.lower() != property_type:
            continue
        if purpose and property_item.purpose.lower() != purpose:
            continue
        if max_price is not None and float(property_item.price) > max_price:
            continue
        if bedrooms is not None and property_item.bedrooms < bedrooms:
            continue
        matches.append(property_item)

    return matches


def recommend_properties(properties, location="", property_type="",
                          max_price=None, bedrooms=None, purpose=""):
    recommendations = []
    location = location.lower().strip()
    property_type = property_type.lower().strip()
    purpose = purpose.lower().strip()

    for property_item in properties:
        score = 0
        property_location = f"{property_item.location} {property_item.address}".lower()

        if location and location in property_location:
            score += 3
        if property_type and property_item.property_type.lower() == property_type:
            score += 3
        if purpose and property_item.purpose.lower() == purpose:
            score += 2
        if max_price is not None and float(property_item.price) <= max_price:
            score += 2
        if bedrooms is not None and property_item.bedrooms >= bedrooms:
            score += 1

        recommendations.append((score, property_item))

    ranked = merge_sort(recommendations, key=lambda item: item[0], reverse=True)
    return [item[1] for item in ranked]


def rank_properties(properties, location="", property_type="", max_price=None,
                    bedrooms=None, purpose=""):
    location = location.lower().strip()
    property_type = property_type.lower().strip()
    purpose = purpose.lower().strip()
    ranked = []

    for property_item in properties:
        score = property_item.inquiry_count * 3
        score += property_item.favorite_count * 2
        score += property_item.view_count
        property_location = f"{property_item.location} {property_item.address}".lower()

        if location and location in property_location:
            score += 30
        if property_type and property_item.property_type.lower() == property_type:
            score += 30
        if purpose and property_item.purpose.lower() == purpose:
            score += 20
        if max_price is not None and float(property_item.price) <= float(max_price):
            score += 15
        if bedrooms is not None and property_item.bedrooms >= int(bedrooms):
            score += 10

        ranked.append((score, property_item))

    ranked = merge_sort(ranked, key=lambda item: item[0], reverse=True)
    return [item[1] for item in ranked]
