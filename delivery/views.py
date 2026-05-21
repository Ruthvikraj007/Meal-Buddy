from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse

from .models import Customer, Restaurant, Item, Cart, Order

import razorpay
from django.conf import settings

# Create your views here.
def index(request):
    return render(request, 'delivery/index.html')

def open_signin(request):
    return render(request, 'delivery/signin.html')

def open_signup(request):
    return render(request, 'delivery/signup.html')

def signup(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        mobile = request.POST.get('mobile')
        address = request.POST.get('address')

        try:
            Customer.objects.get(username = username)
            return HttpResponse("Duplicate username!")
        except:
            Customer.objects.create(
                username = username,
                password = password,
                email = email,
                mobile = mobile,
                address = address,
            )
    return render(request, 'delivery/signin.html')


def signin(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        try:
            Customer.objects.get(username = username, password = password)
            if username == 'admin':
                return render(request, 'delivery/admin_home.html')
            else:
                restaurantList = Restaurant.objects.all()
                return render(request, 'delivery/customer_home.html',{"restaurantList" : restaurantList, "username" : username})

        except Customer.DoesNotExist:
            return render(request, 'delivery/fail.html')
    else:
        return render(request, 'delivery/signin.html')

def customer_home(request, username):
    restaurantList = Restaurant.objects.all()
    return render(request, 'delivery/customer_home.html', {"restaurantList": restaurantList, "username": username})
    
def open_add_restaurant(request):
    return render(request, 'delivery/add_restaurant.html')

def add_restaurant(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        picture = request.POST.get('picture')
        cuisine = request.POST.get('cuisine')
        rating = request.POST.get('rating')
        
        try:
            Restaurant.objects.get(name = name)
            return HttpResponse("Duplicate restaurant!")
        except:
            Restaurant.objects.create(
                name = name,
                picture = picture,
                cuisine = cuisine,
                rating = rating,
            )
    return render(request, 'delivery/admin_home.html')

def open_show_restaurant(request):
    restaurantList = Restaurant.objects.all()
    return render(request, 'delivery/show_restaurants.html',{"restaurantList" : restaurantList})

def open_update_restaurant(request, restaurant_id):
    restaurant = Restaurant.objects.get(id = restaurant_id)
    return render(request, 'delivery/update_restaurant.html', {"restaurant" : restaurant})

def update_restaurant(request, restaurant_id):
    restaurant = Restaurant.objects.get(id = restaurant_id)
    if request.method == 'POST':
        name = request.POST.get('name')
        picture = request.POST.get('picture')
        cuisine = request.POST.get('cuisine')
        rating = request.POST.get('rating')
        
        restaurant.name = name
        restaurant.picture = picture
        restaurant.cuisine = cuisine
        restaurant.rating = rating

        restaurant.save()

    restaurantList = Restaurant.objects.all()
    return render(request, 'delivery/show_restaurants.html',{"restaurantList" : restaurantList})


def delete_restaurant(request, restaurant_id):
    restaurant = Restaurant.objects.get(id = restaurant_id)
    restaurant.delete()

    restaurantList = Restaurant.objects.all()
    return render(request, 'delivery/show_restaurants.html',{"restaurantList" : restaurantList})


def open_update_menu(request, restaurant_id):
    restaurant = Restaurant.objects.get(id = restaurant_id)
    itemList = restaurant.items.all()
    #itemList = Item.objects.all()
    return render(request, 'delivery/update_menu.html',{"itemList" : itemList, "restaurant" : restaurant})
    
def update_menu(request, restaurant_id):
    restaurant = Restaurant.objects.get(id = restaurant_id)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        price = request.POST.get('price')
        vegeterian = request.POST.get('vegeterian') == 'on'
        picture = request.POST.get('picture')
        
        try:
            Item.objects.get(name = name)
            return HttpResponse("Duplicate item!")
        except:
            Item.objects.create(
                restaurant = restaurant,
                name = name,
                description = description,
                price = price,
                vegeterian = vegeterian,
                picture = picture,
            )
        if request.GET.get('from') == 'restaurant':
            return redirect('restaurant_home', restaurant_name=restaurant.name)
    return render(request, 'delivery/admin_home.html')

def view_menu(request, restaurant_id, username):
    restaurant = Restaurant.objects.get(id = restaurant_id)
    itemList = restaurant.items.all()
    #itemList = Item.objects.all()
    return render(request, 'delivery/customer_menu.html'
                  ,{"itemList" : itemList,
                     "restaurant" : restaurant, 
                     "username":username})

def add_to_cart(request, item_id, username):
    item = Item.objects.get(id = item_id)
    customer = Customer.objects.get(username = username)

    cart, created = Cart.objects.get_or_create(customer = customer)

    cart.items.add(item)

    return HttpResponse('added to cart')

def remove_from_cart(request, item_id, username):
    item = Item.objects.get(id = item_id)
    customer = Customer.objects.get(username = username)
    cart = Cart.objects.filter(customer=customer).first()
    
    if cart:
        cart.items.remove(item)
    
    return HttpResponse('removed from cart')

def show_cart(request, username):
    customer = Customer.objects.get(username = username)
    cart = Cart.objects.filter(customer=customer).first()
    items = cart.items.all() if cart else []
    total_price = cart.total_price() if cart else 0

    return render(request, 'delivery/cart.html',{"itemList" : items, "total_price" : total_price, "username":username})

# Checkout View
def checkout(request, username):
    # Fetch customer and their cart
    customer = get_object_or_404(Customer, username=username)
    cart = Cart.objects.filter(customer=customer).first()
    cart_items = cart.items.all() if cart else []
    total_price = cart.total_price() if cart else 0

    if total_price == 0:
        return render(request, 'delivery/checkout.html', {
            'error': 'Your cart is empty!',
        })

    # Initialize Razorpay client
    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

    # Create Razorpay order
    order_data = {
        'amount': int(total_price * 100),  # Amount in paisa
        'currency': 'INR',
        'payment_capture': '1',  # Automatically capture payment
    }
    order = client.order.create(data=order_data)

    # Pass the order details to the frontend
    return render(request, 'delivery/checkout.html', {
        'username': username,
        'cart_items': cart_items,
        'total_price': total_price,
        'razorpay_key_id': settings.RAZORPAY_KEY_ID,
        'order_id': order['id'],  # Razorpay order ID
        'amount': total_price,
    })


# Orders Page
def orders(request, username):
    customer = get_object_or_404(Customer, username=username)
    cart = Cart.objects.filter(customer=customer).first()

    # Fetch cart items and total price before clearing the cart
    cart_items = list(cart.items.all()) if cart else []
    total_price = cart.total_price() if cart else 0

    # Save order in database if there are items in the cart
    if cart_items:
        order = Order.objects.create(customer=customer, total_price=total_price)
        order.items.set(cart_items)
        # Clear the cart after saving the order
        if cart:
            cart.items.clear()

    return render(request, 'delivery/orders.html', {
        'username': username,
        'customer': customer,
        'cart_items': cart_items,
        'total_price': total_price,
    })


# Admin Orders Page
def admin_orders(request):
    orderList = Order.objects.all().order_by('-created_at')
    return render(request, 'delivery/admin_orders.html', {"orderList": orderList})


# Payment Failed Page
def payment_failed(request, username):
    customer = get_object_or_404(Customer, username=username)
    error_code = request.GET.get('error_code', 'BAD_REQUEST_ERROR')
    error_description = request.GET.get('error_description', 'Payment failed or canceled by user.')
    return render(request, 'delivery/payment_failed.html', {
        'username': username,
        'customer': customer,
        'error_code': error_code,
        'error_description': error_description,
    })


# Razorpay Full Page Redirect Callback
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import redirect
from django.urls import reverse

@csrf_exempt
def razorpay_callback(request, username):
    customer = get_object_or_404(Customer, username=username)
    
    print("=== RAZORPAY CALLBACK ===")
    print("METHOD:", request.method)
    print("POST:", dict(request.POST))
    print("GET:", dict(request.GET))
    
    error_code = request.POST.get('error[code]') or request.GET.get('error[code]')
    error_desc = request.POST.get('error[description]') or request.GET.get('error[description]')
    payment_id = request.POST.get('razorpay_payment_id') or request.GET.get('razorpay_payment_id')
    signature = request.POST.get('razorpay_signature') or request.GET.get('razorpay_signature')
    status = request.POST.get('status') or request.GET.get('status') or request.GET.get('error[metadata][payment_id]')
    
    # If there is an error code, or status is fail, or signature is missing, or payment_id is missing, it is a failure
    if error_code or status == 'fail' or not payment_id or not signature:
        desc = error_desc or "Payment failed or was canceled at bank gateway."
        code = error_code or "BAD_REQUEST_ERROR"
        return redirect(f"{reverse('payment_failed', args=[username])}?error_code={code}&error_description={desc}")
        
    return redirect('orders', username=username)


def restaurant_signin(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        try:
            # Case insensitive check for restaurant name
            restaurant = Restaurant.objects.get(name__iexact=username, password=password)
            return redirect('restaurant_home', restaurant_name=restaurant.name)
        except Restaurant.DoesNotExist:
            return render(request, 'delivery/fail.html')
    return redirect('open_signin')


def restaurant_home(request, restaurant_name):
    # Fetch restaurant by name (case-insensitive)
    restaurant = get_object_or_404(Restaurant, name__iexact=restaurant_name)
    itemList = restaurant.items.all()
    
    # Query all orders containing items from this restaurant
    all_orders = Order.objects.filter(items__restaurant=restaurant).distinct().order_by('-created_at')
    
    # Enrich order objects with items specific to this restaurant and calculate sub-totals
    orders_data = []
    for order in all_orders:
        res_items = order.items.filter(restaurant=restaurant)
        sub_total = sum(item.price for item in res_items)
        orders_data.append({
            'order': order,
            'items': res_items,
            'sub_total': sub_total
        })
        
    return render(request, 'delivery/restaurant_home.html', {
        'restaurant': restaurant,
        'itemList': itemList,
        'orders_data': orders_data,
    })


def delete_menu_item(request, item_id):
    item = get_object_or_404(Item, id=item_id)
    restaurant_name = item.restaurant.name
    item.delete()
    return redirect('restaurant_home', restaurant_name=restaurant_name)


def customer_orders(request, username):
    customer = get_object_or_404(Customer, username=username)
    orders = Order.objects.filter(customer=customer).order_by('-created_at')
    active_orders = orders.exclude(status__in=['Received', 'Declined'])
    history_orders = orders.filter(status__in=['Received', 'Declined'])
    return render(request, 'delivery/customer_orders.html', {
        'username': username,
        'customer': customer,
        'orders': orders,
        'active_orders': active_orders,
        'history_orders': history_orders,
    })

def customer_orders_fragment(request, username):
    customer = get_object_or_404(Customer, username=username)
    orders = Order.objects.filter(customer=customer).order_by('-created_at')
    active_orders = orders.exclude(status__in=['Received', 'Declined'])
    history_orders = orders.filter(status__in=['Received', 'Declined'])
    return render(request, 'delivery/customer_orders_fragment.html', {
        'username': username,
        'customer': customer,
        'active_orders': active_orders,
        'history_orders': history_orders,
    })

def restaurant_orders_fragment(request, restaurant_name):
    restaurant = get_object_or_404(Restaurant, name__iexact=restaurant_name)
    all_orders = Order.objects.filter(items__restaurant=restaurant).distinct().order_by('-created_at')
    orders_data = []
    for order in all_orders:
        res_items = order.items.filter(restaurant=restaurant)
        sub_total = sum(item.price for item in res_items)
        orders_data.append({
            'order': order,
            'items': res_items,
            'sub_total': sub_total
        })
    return render(request, 'delivery/restaurant_orders_fragment.html', {
        'restaurant': restaurant,
        'orders_data': orders_data,
    })



from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def restaurant_accept_order(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    order.status = 'Accepted'
    order.save()
    return JsonResponse({'success': True, 'status': order.status})


@csrf_exempt
def restaurant_decline_order(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    order.status = 'Declined'
    order.save()
    return JsonResponse({'success': True, 'status': order.status})


@csrf_exempt
def restaurant_out_for_delivery(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    order.status = 'Out for Delivery'
    order.save()
    return JsonResponse({'success': True, 'status': order.status})


@csrf_exempt
def customer_receive_order(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    order.status = 'Received'
    order.save()
    return JsonResponse({'success': True, 'status': order.status})


def restaurant_poll_orders(request, restaurant_name):
    restaurant = get_object_or_404(Restaurant, name__iexact=restaurant_name)
    last_order_id = request.GET.get('last_order_id', 0)
    try:
        last_order_id = int(last_order_id)
    except ValueError:
        last_order_id = 0

    new_orders = Order.objects.filter(items__restaurant=restaurant, id__gt=last_order_id).distinct()
    
    has_new = new_orders.exists()
    latest_id = last_order_id
    if has_new:
        latest_id = new_orders.order_by('-id').first().id
        
    # Check if any active orders have changed status
    reload_page = False
    active_statuses = request.GET.get('active_statuses', '')
    if active_statuses:
        for item in active_statuses.split(','):
            if ':' in item:
                oid, ostatus = item.split(':')
                try:
                    order = Order.objects.get(id=int(oid))
                    # Normalize string representations for comparison
                    if order.status.strip().lower() != ostatus.strip().lower():
                        reload_page = True
                        break
                except (Order.DoesNotExist, ValueError):
                    pass

    return JsonResponse({
        'new_orders': has_new,
        'latest_order_id': latest_id,
        'reload_page': reload_page
    })




