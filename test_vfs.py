from vfs.operations import mkdir, create, write, read, ls, delete, stat

# 1. Membuat folder
folder = mkdir("uji_folder")
print("Folder:", folder)

# 2. Membuat file
file = create("catatan.txt", folder["nomor"])
print("File:", file)

# 3. Menulis isi file
write("catatan.txt", "Uji VFS berhasil", folder["nomor"])

# 4. Membaca isi file
print("Isi file:", read("catatan.txt", folder["nomor"]))

# 5. Melihat isi root
print("Isi Root:", ls(0))

# 6. Melihat informasi disk
print("Informasi Disk:", stat())

# 7. Menghapus file dan folder
delete("catatan.txt", folder["nomor"])
delete("uji_folder")

print("Pengujian selesai!")