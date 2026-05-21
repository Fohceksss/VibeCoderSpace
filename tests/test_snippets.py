def register_and_login(client):
    client.post("/register", data={
        "username": "user1",
        "email": "user1@test.com",
        "password": "123456"
    }, follow_redirects=False)

    response = client.post("/login", data={
        "username": "user1",
        "password": "123456"
    }, follow_redirects=False)

    return response.cookies


def test_create_snippet(client):
    cookies = register_and_login(client)

    response = client.post("/create", data={
        "title": "Test Snippet",
        "language": "python",
        "code": "print('hello')"
    }, cookies=cookies, follow_redirects=False)

    assert response.status_code == 303


def test_like_snippet(client):
    cookies = register_and_login(client)

    client.post("/create", data={
        "title": "Like Test",
        "language": "python",
        "code": "print(1)"
    }, cookies=cookies)

    response = client.post("/snippet/1/like", cookies=cookies)

    assert response.status_code == 200
    assert response.json()["liked"] is True