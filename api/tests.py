from decimal import Decimal
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Category, Product, Order
from .serializers import CategorySerializer, ProductSerializer, OrderSerializer


class CategorySerializerTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(title="Eletrônicos")
        self.serializer = CategorySerializer(instance=self.category)

    def test_category_serialization(self):
        data = self.serializer.data
        self.assertEqual(set(data.keys()), {'id', 'title'})
        self.assertEqual(data['title'], "Eletrônicos")

    def test_category_invalid_data(self):
        serializer = CategorySerializer(data={'title': ''})
        self.assertFalse(serializer.is_valid())
        self.assertIn('title', serializer.errors)


class ProductSerializerTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(title="Livros")
        self.product = Product.objects.create(
            name="Clean Code",
            price=Decimal("120.50"),
            active=True,
            category=self.category
        )

    def test_product_serialization(self):
        serializer = ProductSerializer(instance=self.product)
        data = serializer.data
        self.assertEqual(data['name'], "Clean Code")
        self.assertEqual(data['price'], "120.50")
        self.assertEqual(data['category']['title'], "Livros")

    def test_product_deserialization_valid(self):
        payload = {
            "name": "Python Fluente",
            "price": "150.00",
            "active": True,
            "category_id": self.category.id
        }
        serializer = ProductSerializer(data=payload)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        product = serializer.save()
        self.assertEqual(product.category, self.category)

    def test_product_negative_price_invalid(self):
        payload = {
            "name": "Produto Inválido",
            "price": "-10.00",
            "category_id": self.category.id
        }
        serializer = ProductSerializer(data=payload)
        self.assertFalse(serializer.is_valid())
        self.assertIn('price', serializer.errors)


class OrderSerializerTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(title="Periféricos")
        self.prod1 = Product.objects.create(
            name="Teclado Mecânico", price=Decimal("350.00"), category=self.category
        )
        self.prod2 = Product.objects.create(
            name="Mouse Gamer", price=Decimal("200.00"), category=self.category
        )

    def test_order_creation_and_serialization(self):
        payload = {
            "product_ids": [self.prod1.id, self.prod2.id]
        }
        serializer = OrderSerializer(data=payload)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        order = serializer.save()

        self.assertEqual(order.products.count(), 2)
        
        output_data = OrderSerializer(instance=order).data
        self.assertEqual(len(output_data['products']), 2)
        self.assertIn('created_at', output_data)

    def test_order_empty_products_invalid(self):
        serializer = OrderSerializer(data={"product_ids": []})
        self.assertFalse(serializer.is_valid())
        self.assertIn("product_ids", serializer.errors)


class CategoryViewSetTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="testpassword")
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

        self.category = Category.objects.create(title="Ficção")
        self.list_url = reverse("category-list")
        self.detail_url = reverse("category-detail", kwargs={"pk": self.category.id})

    def test_list_categories(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["results"][0]["title"], self.category.title)

    def test_retrieve_category(self):
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], self.category.title)

    def test_create_category(self):
        payload = {"title": "Tecnologia"}
        response = self.client.post(self.list_url, data=payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Category.objects.count(), 2)

    def test_update_category(self):
        payload = {"title": "Ficção Científica"}
        response = self.client.put(self.detail_url, data=payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.category.refresh_from_db()
        self.assertEqual(self.category.title, "Ficção Científica")

    def test_delete_category(self):
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Category.objects.count(), 0)


class ProductViewSetTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="testpassword")
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

        self.category = Category.objects.create(title="Livros")
        self.product = Product.objects.create(
            name="Clean Code",
            price=Decimal("99.90"),
            active=True,
            category=self.category,
        )
        self.list_url = reverse("product-list")
        self.detail_url = reverse("product-detail", kwargs={"pk": self.product.id})

    def test_list_products(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["results"][0]["name"], self.product.name)

    def test_retrieve_product(self):
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], self.product.name)

    def test_create_product(self):
        payload = {
            "name": "Python Fluente",
            "price": "120.00",
            "active": True,
            "category_id": self.category.id,
        }
        response = self.client.post(self.list_url, data=payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Product.objects.count(), 2)

    def test_update_product(self):
        payload = {
            "name": "Clean Code - 2ª Edição",
            "price": "110.00",
            "active": True,
            "category_id": self.category.id,
        }
        response = self.client.put(self.detail_url, data=payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertEqual(self.product.name, "Clean Code - 2ª Edição")

    def test_delete_product(self):
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Product.objects.count(), 0)


class OrderViewSetTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="testpassword")
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

        self.category = Category.objects.create(title="Livros")
        self.product_1 = Product.objects.create(
            name="Livro A", price=Decimal("50.00"), category=self.category
        )
        self.product_2 = Product.objects.create(
            name="Livro B", price=Decimal("75.00"), category=self.category
        )
        self.order = Order.objects.create()
        self.order.products.add(self.product_1)

        self.list_url = reverse("order-list")
        self.detail_url = reverse("order-detail", kwargs={"pk": self.order.id})

    def test_list_orders(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)

    def test_retrieve_order(self):
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.order.id)

    def test_create_order(self):
        payload = {"product_ids": [self.product_1.id, self.product_2.id]}
        response = self.client.post(self.list_url, data=payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Order.objects.count(), 2)

    def test_update_order(self):
        payload = {"product_ids": [self.product_2.id]}
        response = self.client.put(self.detail_url, data=payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.order.refresh_from_db()
        self.assertEqual(list(self.order.products.all()), [self.product_2])

    def test_delete_order(self):
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Order.objects.count(), 0)
