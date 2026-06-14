class GeneralConvig:
    ADMIN_EMAIL = "admin"
    SECRET_KEY = "1a62bdfb4aa9580692071152697eb871"

class TestingConfig(GeneralConvig):
    SQLALCHEMY_DATABASE_URI = (
        "mysql+mysqlconnector://root:Johnperry144@localhost:3307/emailpractice_db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False