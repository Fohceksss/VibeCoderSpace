def test_register(client):
    response = client.post("/register", data={
        "username": "testuse2r",
        "email": "test@test.com",
        "password": "123456"
    }, follow_redirects=False)
    assert response.status_code == 303


def test_register_duplicate_username(client):
    client.post("/register", data={
        "username": "dupuser",
        "email": "dup@test.com",
        "password": "123456"
    }, follow_redirects=False)

    response = client.post("/register", data={
        "username": "dupuser",
        "email": "dup2@test.com",
        "password": "123456"
    })

    assert "нікнейм вже зайнятий" in response.text


def test_login_success(client):
    client.post("/register", data={
        "username": "loginuser",
        "email": "login@test.com",
        "password": "123456"
    }, follow_redirects=False)

    response = client.post("/login", data={
        "username": "loginuser",
        "password": "123456"
    }, follow_redirects=False)
    assert response.status_code == 303

def test_login_fail(client):
    response = client.post("/login", data={
        "username": "wrong",
        "password": "wrong"
    }, follow_redirects=False)
    assert "Невірний логін або пароль" in response.text