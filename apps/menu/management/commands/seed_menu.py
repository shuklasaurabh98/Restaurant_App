"""Seed common restaurant menu categories and dishes."""

from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from apps.menu.models import Category, Food

CATEGORIES = [
    ("Starter", "Crispy bites and shareable openers", 1),
    ("Soup", "Hot bowls to start the meal", 2),
    ("Pizza", "Wood-fired and oven classics", 3),
    ("Burger", "Stacked burgers and sides", 4),
    ("Indian", "Curries, breads, and thalis", 5),
    ("Chinese", "Indo-Chinese favourites", 6),
    ("Italian", "Italian mains beyond pasta", 7),
    ("Pasta", "Creamy and tomato pastas", 8),
    ("Desserts", "Sweet finishes", 9),
    ("Drinks", "Hot, cold, and fresh beverages", 10),
    ("Combos", "Value meals for one or more", 11),
]

# (category, name, price, diet, spicy, description, tags, popular, featured, image_static, discount)
FOODS = [
    # Starters
    ("Starter", "Veg Spring Rolls", "179", "veg", "mild", "Crispy rolls stuffed with mixed vegetables, served with sweet chilli.", "starter,veg,crispy", True, False, "images/gallery/dish-salad.jpg", "0"),
    ("Starter", "Paneer Tikka", "289", "veg", "medium", "Tandoor-roasted cottage cheese with peppers and mint chutney.", "starter,tandoor,paneer", True, True, "images/gallery/dish-indian.jpg", "10"),
    ("Starter", "Chicken Wings", "329", "non_veg", "hot", "Crispy fried wings tossed in hot garlic sauce.", "starter,chicken,spicy", True, False, "images/gallery/dish-steak.jpg", "0"),
    ("Starter", "Loaded Nachos", "249", "veg", "mild", "Corn chips with cheese sauce, salsa, jalapeños, and sour cream.", "starter,share", False, False, "images/gallery/dish-salad.jpg", "0"),
    ("Starter", "Garlic Bread", "149", "veg", "none", "Toasted baguette with garlic butter and herbs.", "starter,bread", False, False, "images/gallery/dish-pizza.jpg", "0"),
    ("Starter", "Hummus with Pita", "199", "veg", "none", "Creamy hummus, olive oil, paprika, warm pita bread.", "starter,healthy", False, False, "images/gallery/dish-salad.jpg", "0"),
    ("Starter", "Chilli Paneer Dry", "269", "veg", "hot", "Indo-Chinese paneer tossed with peppers and chilli sauce.", "starter,chinese,paneer", True, False, "images/gallery/dish-indian.jpg", "0"),
    ("Starter", "Fish Fingers", "349", "non_veg", "mild", "Crumbed fish strips with tartar sauce.", "starter,seafood", False, False, "images/gallery/dish-seafood.jpg", "0"),
    # Soup
    ("Soup", "Tomato Basil Soup", "149", "veg", "none", "Classic tomato soup finished with cream and basil.", "soup,veg", True, False, "", "0"),
    ("Soup", "Sweet Corn Soup", "159", "veg", "none", "Creamy sweet corn soup, mildly seasoned.", "soup,veg", False, False, "", "0"),
    ("Soup", "Veg Manchow Soup", "169", "veg", "medium", "Spicy Indo-Chinese soup topped with fried noodles.", "soup,spicy", True, False, "", "0"),
    ("Soup", "Hot & Sour Chicken Soup", "189", "non_veg", "hot", "Tangy chicken soup with mushrooms and chilli.", "soup,chicken", False, False, "", "0"),
    ("Soup", "Chicken Clear Soup", "179", "non_veg", "none", "Light broth with shredded chicken and herbs.", "soup,light", False, False, "", "0"),
    # Pizza
    ("Pizza", "Margherita Pizza", "299", "veg", "none", "Tomato sauce, mozzarella, fresh basil.", "pizza,veg,classic", True, True, "images/gallery/dish-pizza.jpg", "5"),
    ("Pizza", "Farmhouse Pizza", "399", "veg", "mild", "Onion, capsicum, mushroom, tomato, mozzarella.", "pizza,veg", True, False, "images/gallery/dish-pizza.jpg", "0"),
    ("Pizza", "Paneer Tikka Pizza", "429", "veg", "medium", "Tandoori paneer, onion, capsicum on cheese base.", "pizza,paneer", True, False, "images/gallery/dish-pizza.jpg", "0"),
    ("Pizza", "Pepperoni Pizza", "449", "non_veg", "mild", "Classic pepperoni with mozzarella.", "pizza,nonveg", True, False, "images/gallery/dish-pizza.jpg", "0"),
    ("Pizza", "BBQ Chicken Pizza", "469", "non_veg", "mild", "BBQ chicken, onion, mozzarella, BBQ drizzle.", "pizza,chicken", True, True, "images/gallery/dish-pizza.jpg", "10"),
    ("Pizza", "Corn & Cheese Pizza", "349", "veg", "none", "Sweet corn and double cheese.", "pizza,kids", False, False, "images/gallery/dish-pizza.jpg", "0"),
    # Burger
    ("Burger", "Classic Veg Burger", "149", "veg", "none", "Veg patty, lettuce, tomato, mayo in toasted bun.", "burger,veg", True, False, "images/gallery/dish-burger.jpg", "0"),
    ("Burger", "Paneer Burger", "199", "veg", "mild", "Grilled paneer patty with spicy mayo.", "burger,paneer", False, False, "images/gallery/dish-burger.jpg", "0"),
    ("Burger", "Chicken Burger", "229", "non_veg", "mild", "Crispy chicken fillet, cheese, lettuce, mayo.", "burger,chicken", True, True, "images/gallery/dish-burger.jpg", "0"),
    ("Burger", "Cheese Burst Burger", "249", "non_veg", "none", "Chicken patty with molten cheese slice.", "burger,cheese", True, False, "images/gallery/dish-burger.jpg", "5"),
    ("Burger", "Mushroom Swiss Burger", "219", "veg", "none", "Mushroom patty with cheese and caramelised onion.", "burger,veg", False, False, "images/gallery/dish-burger.jpg", "0"),
    # Indian
    ("Indian", "Paneer Butter Masala", "329", "veg", "mild", "Cottage cheese in rich tomato-butter gravy.", "indian,paneer,curry", True, True, "images/gallery/dish-indian.jpg", "0"),
    ("Indian", "Dal Makhani", "279", "veg", "none", "Slow-cooked black lentils with butter and cream.", "indian,dal", True, False, "images/gallery/dish-indian.jpg", "0"),
    ("Indian", "Butter Chicken", "379", "non_veg", "mild", "Tandoori chicken in creamy tomato gravy.", "indian,chicken,popular", True, True, "images/gallery/dish-indian.jpg", "10"),
    ("Indian", "Chicken Biryani", "349", "non_veg", "medium", "Fragrant basmati rice layered with spiced chicken.", "indian,biryani", True, True, "images/gallery/dish-indian.jpg", "0"),
    ("Indian", "Veg Biryani", "279", "veg", "medium", "Aromatic rice with mixed vegetables and spices.", "indian,biryani,veg", True, False, "images/gallery/dish-indian.jpg", "0"),
    ("Indian", "Butter Naan", "59", "veg", "none", "Soft tandoor naan brushed with butter.", "indian,bread", True, False, "", "0"),
    ("Indian", "Garlic Naan", "69", "veg", "none", "Naan topped with garlic and coriander.", "indian,bread", True, False, "", "0"),
    ("Indian", "Chole Bhature", "249", "veg", "medium", "Spiced chickpeas with fluffy fried bhature.", "indian,punjabi", True, False, "images/gallery/dish-indian.jpg", "0"),
    ("Indian", "Egg Curry", "259", "egg", "medium", "Boiled eggs in onion-tomato masala.", "indian,egg", False, False, "images/gallery/dish-indian.jpg", "0"),
    ("Indian", "Tandoori Chicken (Half)", "329", "non_veg", "medium", "Classic tandoori chicken with mint chutney.", "indian,tandoor", True, False, "images/gallery/dish-steak.jpg", "0"),
    # Chinese
    ("Chinese", "Veg Hakka Noodles", "229", "veg", "mild", "Stir-fried noodles with mixed vegetables.", "chinese,noodles", True, False, "images/gallery/dish-pasta.jpg", "0"),
    ("Chinese", "Chicken Hakka Noodles", "269", "non_veg", "mild", "Noodles tossed with chicken and veggies.", "chinese,noodles,chicken", True, False, "images/gallery/dish-pasta.jpg", "0"),
    ("Chinese", "Veg Fried Rice", "219", "veg", "none", "Wok-tossed rice with vegetables and soya.", "chinese,rice", True, False, "", "0"),
    ("Chinese", "Chicken Fried Rice", "259", "non_veg", "none", "Fried rice with chicken pieces.", "chinese,rice,chicken", True, False, "", "0"),
    ("Chinese", "Gobi Manchurian", "249", "veg", "hot", "Crispy cauliflower in Manchurian sauce.", "chinese,manchurian", True, True, "images/gallery/dish-salad.jpg", "0"),
    ("Chinese", "Chilli Chicken", "319", "non_veg", "hot", "Battered chicken tossed in chilli garlic sauce.", "chinese,spicy,chicken", True, False, "images/gallery/dish-steak.jpg", "0"),
    ("Chinese", "Veg Manchurian Gravy", "239", "veg", "medium", "Vegetable dumplings in spicy gravy.", "chinese,veg", False, False, "", "0"),
    # Italian
    ("Italian", "Veg Lasagna", "349", "veg", "none", "Layered pasta with vegetables, cheese, and tomato sauce.", "italian,bake", True, False, "images/gallery/dish-pasta.jpg", "0"),
    ("Italian", "Chicken Lasagna", "399", "non_veg", "none", "Lasagna with chicken ragu and béchamel.", "italian,chicken", False, False, "images/gallery/dish-pasta.jpg", "0"),
    ("Italian", "Mushroom Risotto", "369", "veg", "none", "Creamy arborio rice with mushrooms and parmesan.", "italian,risotto", True, False, "images/gallery/dish-pasta.jpg", "0"),
    ("Italian", "Bruschetta", "199", "veg", "none", "Toasted bread with tomato, basil, and olive oil.", "italian,starter", False, False, "images/gallery/dish-salad.jpg", "0"),
    ("Italian", "Grilled Chicken Steak", "449", "non_veg", "none", "Herb-marinated chicken steak with mashed potato.", "italian,grill", True, True, "images/gallery/dish-steak.jpg", "0"),
    # Pasta
    ("Pasta", "Pasta Arrabbiata", "279", "veg", "hot", "Penne in spicy tomato chilli sauce.", "pasta,spicy", True, False, "images/gallery/dish-pasta.jpg", "0"),
    ("Pasta", "Pasta Alfredo", "299", "veg", "none", "Creamy Alfredo sauce with fettuccine.", "pasta,cream", True, True, "images/gallery/dish-pasta.jpg", "5"),
    ("Pasta", "Chicken Alfredo Pasta", "349", "non_veg", "none", "Alfredo pasta topped with grilled chicken.", "pasta,chicken", True, False, "images/gallery/dish-pasta.jpg", "0"),
    ("Pasta", "Pesto Pasta", "319", "veg", "none", "Basil pesto tossed with pasta and pine nuts.", "pasta,pesto", False, False, "images/gallery/dish-pasta.jpg", "0"),
    ("Pasta", "Mac & Cheese", "269", "veg", "none", "Baked macaroni in cheese sauce.", "pasta,kids,cheese", True, False, "images/gallery/dish-pasta.jpg", "0"),
    ("Pasta", "Spaghetti Aglio e Olio", "259", "veg", "mild", "Garlic, olive oil, chilli flakes, parsley.", "pasta,classic", False, False, "images/gallery/dish-pasta.jpg", "0"),
    # Desserts
    ("Desserts", "Chocolate Brownie", "179", "veg", "none", "Warm brownie with chocolate sauce.", "dessert,chocolate", True, True, "images/gallery/dish-dessert.jpg", "0"),
    ("Desserts", "Brownie with Ice Cream", "229", "veg", "none", "Brownie served with vanilla ice cream.", "dessert,icecream", True, False, "images/gallery/dish-dessert.jpg", "0"),
    ("Desserts", "Gulab Jamun (2 pcs)", "99", "veg", "none", "Soft milk dumplings in sugar syrup.", "dessert,indian", True, False, "images/gallery/dish-dessert.jpg", "0"),
    ("Desserts", "New York Cheesecake", "249", "veg", "none", "Creamy baked cheesecake slice.", "dessert,cake", True, False, "images/gallery/dish-dessert.jpg", "0"),
    ("Desserts", "Tiramisu", "269", "egg", "none", "Coffee-soaked ladyfingers with mascarpone.", "dessert,italian", False, False, "images/gallery/dish-dessert.jpg", "0"),
    ("Desserts", "Ice Cream Scoop", "79", "veg", "none", "Choice of vanilla, chocolate, or strawberry.", "dessert,icecream", False, False, "images/gallery/dish-dessert.jpg", "0"),
    # Drinks
    ("Drinks", "Fresh Lime Soda", "79", "veg", "none", "Sweet, salt, or mixed lime soda.", "drink,mocktail", True, False, "", "0"),
    ("Drinks", "Virgin Mojito", "129", "veg", "none", "Mint, lime, soda, crushed ice.", "drink,mocktail", True, True, "", "0"),
    ("Drinks", "Cold Coffee", "149", "veg", "none", "Chilled coffee blended with ice cream.", "drink,coffee", True, False, "", "0"),
    ("Drinks", "Masala Chai", "49", "veg", "none", "Spiced Indian tea.", "drink,hot", True, False, "", "0"),
    ("Drinks", "Filter Coffee", "69", "veg", "none", "South Indian style filter coffee.", "drink,hot,coffee", False, False, "", "0"),
    ("Drinks", "Fresh Orange Juice", "119", "veg", "none", "Freshly squeezed orange juice.", "drink,juice", True, False, "", "0"),
    ("Drinks", "Soft Drink (Can)", "60", "veg", "none", "Assorted soft drinks.", "drink,soda", False, False, "", "0"),
    ("Drinks", "Mineral Water", "30", "veg", "none", "Packaged drinking water 1L.", "drink,water", False, False, "", "0"),
    ("Drinks", "Lassi (Sweet / Salted)", "99", "veg", "none", "Thick yoghurt lassi.", "drink,indian", True, False, "", "0"),
    # Combos
    ("Combos", "Veg Meal Combo", "349", "veg", "mild", "Veg curry + dal + rice/naan + salad + sweet.", "combo,veg,value", True, True, "images/gallery/dish-indian.jpg", "10"),
    ("Combos", "Non-Veg Meal Combo", "429", "non_veg", "mild", "Butter chicken + rice/naan + salad + sweet.", "combo,chicken,value", True, True, "images/gallery/dish-indian.jpg", "10"),
    ("Combos", "Pizza + Drink Combo", "399", "veg", "none", "Any regular veg pizza with a soft drink.", "combo,pizza", True, False, "images/gallery/dish-pizza.jpg", "5"),
    ("Combos", "Burger Meal", "299", "non_veg", "none", "Chicken burger + fries + soft drink.", "combo,burger", True, False, "images/gallery/dish-burger.jpg", "0"),
    ("Combos", "Couple Special", "799", "non_veg", "mild", "2 mains + 1 starter + 2 drinks + 1 dessert.", "combo,couple", True, True, "images/gallery/dining-03.jpg", "15"),
    ("Combos", "Family Feast (4)", "1499", "non_veg", "mild", "4 mains + 2 starters + 4 naan + 4 drinks + dessert.", "combo,family", True, False, "images/gallery/dining-01.jpg", "12"),
    ("Combos", "Chinese Combo", "379", "veg", "medium", "Hakka noodles + Manchurian + soup.", "combo,chinese", False, False, "images/gallery/dish-pasta.jpg", "0"),
]


class Command(BaseCommand):
    help = "Seed categories and common restaurant menu items."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete existing menu foods/categories before seeding.",
        )

    def handle(self, *args, **options):
        if options["reset"]:
            Food.objects.all().delete()
            Category.objects.all().delete()
            self.stdout.write(self.style.WARNING("Cleared existing menu data."))

        cat_map = {}
        for name, desc, order in CATEGORIES:
            cat, _ = Category.objects.update_or_create(
                slug=slugify(name),
                defaults={
                    "name": name,
                    "description": desc,
                    "sort_order": order,
                    "is_active": True,
                },
            )
            cat_map[name] = cat

        created = 0
        updated = 0
        for (
            cat_name,
            name,
            price,
            diet,
            spicy,
            description,
            tags,
            popular,
            featured,
            image_static,
            discount,
        ) in FOODS:
            slug = slugify(name)
            menu_image = Path(settings.BASE_DIR) / "static" / "images" / "menu" / f"{slug}.jpg"
            if menu_image.exists():
                image_static = f"images/menu/{slug}.jpg"
            defaults = {
                "category": cat_map[cat_name],
                "name": name,
                "description": description,
                "price": Decimal(price),
                "discount": Decimal(discount),
                "diet_type": diet,
                "spicy_level": spicy,
                "tags": tags,
                "is_popular": popular,
                "is_featured": featured,
                "is_available": True,
                "image_static": image_static,
                "preparation_time": 20,
                "rating": Decimal("4.50"),
                "reviews_count": 12 if popular else 4,
            }
            obj, was_created = Food.objects.update_or_create(slug=slug, defaults=defaults)
            if was_created:
                created += 1
            else:
                updated += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Menu ready: {Category.objects.count()} categories, "
                f"{Food.objects.count()} items ({created} created, {updated} updated)."
            )
        )
