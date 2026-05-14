import re

with open("public/services.py", "r") as f:
    content = f.read()

old_str = """
    def get_profile_details(self, request):
        
        user = request.user
        
        return Response({
            "id": user.id,
            "email": user.email,
            "last_login": user.last_login,
        })
"""

new_str = """
    def get_profile_details(self, request):
        user = request.user
        if not user.is_authenticated:
            return Response({"id": None, "email": None}, status=401)
        return Response({
            "id": user.id,
            "email": user.email,
            "last_login": user.last_login,
        })
"""

# Try precise replacement first
if old_str[1:] in content:
    content = content.replace(old_str[1:], new_str[1:])
else:
    # Use regex if spaces don't match
    pattern = re.compile(r"def get_profile_details\(self, request\):.*?return Response\({.*?\"id\": user\.id,.*?\"email\": user\.email,.*?\"last_login\": user\.last_login,.*?}\)", re.DOTALL)
    content = pattern.sub(new_str[1:].strip(), content)

with open("public/services.py", "w") as f:
    f.write(content)
print("Done")
