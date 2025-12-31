import json
import os
from src.core.storage import StorageInterface

class JsonStorage(StorageInterface):
    def __init__(self, file_path="data/database.json"):
        self.file_path = file_path
        self._ensure_exists()
        self._load()

    def _ensure_exists(self):
        if not os.path.exists(self.file_path):
            initial_data = {"products": [], "admins": [12345678], "users": []} # Substitua pelo seu ID
            os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
            with open(self.file_path, 'w') as f:
                json.dump(initial_data, f, indent=4)

    def _load(self):
        with open(self.file_path, 'r', encoding='utf-8') as f:
            self.data = json.load(f)

    def _save(self):
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=4, ensure_ascii=False)

    def get_all_products(self):
        return self.data["products"]
    
    def get_products_by_category(self, categoria_nome):
        """Busca produtos onde a categoria informada está na lista de categorias do produto"""
        todos_produtos = self.get_all_products()
        
        return [
            p for p in todos_produtos 
            if isinstance(p.get('categoria'), list) and categoria_nome in p['categoria']
        ]

    def add_product(self, product_data):
        self.data["products"].append(product_data)
        self._save()

    def is_admin(self, user_id):
        return user_id in self.data["admins"]
    
    def add_to_cart(self, user_id, product_id):
        # Garante que a chave 'carts' existe
        if "carts" not in self.data:
            self.data["carts"] = {}
        
        user_id_str = str(user_id)
        if user_id_str not in self.data["carts"]:
            self.data["carts"][user_id_str] = []
        
        # Adiciona o ID do produto ao carrinho do usuário
        self.data["carts"][user_id_str].append(product_id)
        self._save()
    
    def get_cart_items(self, user_id):
        """Retorna a lista completa de produtos que estão no carrinho do utilizador"""
        u_id = str(user_id)
        if "carts" not in self.data or u_id not in self.data["carts"]:
            return []
        
        item_ids = self.data["carts"][u_id]
        todos_produtos = self.get_all_products()
        
        # Filtra os detalhes dos produtos baseando-se nos IDs que estão no carrinho
        itens_no_carrinho = []
        for p_id in item_ids:
            produto = next((p for p in todos_produtos if p['id'] == p_id), None)
            if produto:
                itens_no_carrinho.append(produto)
        
        return itens_no_carrinho
    
    def clear_cart(self, user_id):
        """Remove todos os itens do carrinho do usuário"""
        u_id = str(user_id)
        if "carts" in self.data and u_id in self.data["carts"]:
            self.data["carts"][u_id] = []
            self._save()
            return True
        return False

    def save_order(self, order_data):
        """Salva o pedido finalizado no JSON"""
        if "orders" not in self.data:
            self.data["orders"] = []
        
        self.data["orders"].append(order_data)
        self._save()

    def delete_product(self, product_id):
        """Remove um produto do catálogo pelo ID"""
        if "products" in self.data:
            # Filtra a lista mantendo apenas quem NÃO tem o ID informado
            original_count = len(self.data["products"])
            self.data["products"] = [p for p in self.data["products"] if p['id'] != product_id]
            
            if len(self.data["products"]) < original_count:
                self._save()
                return True
        return False