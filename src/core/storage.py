from abc import ABC, abstractmethod

class StorageInterface(ABC):
    @abstractmethod
    def get_all_products(self):
        pass

    @abstractmethod
    def add_product(self, product_data):
        pass

    @abstractmethod
    def is_admin(self, user_id):
        pass

    @abstractmethod
    def get_products_by_category(self, categoria_nome):
        pass

    @abstractmethod
    def add_product(self, product_data):
        pass

    @abstractmethod
    def is_admin(self, user_id):
        pass
    
    @abstractmethod
    def add_to_cart(self, user_id, product_id):
        pass

    @abstractmethod
    def get_cart_items(self, user_id):
        pass

    @abstractmethod
    def clear_cart(self, user_id):
        pass

    @abstractmethod
    def save_order(self, order_data):
        pass

    @abstractmethod
    def delete_product(self, product_id):
        pass

