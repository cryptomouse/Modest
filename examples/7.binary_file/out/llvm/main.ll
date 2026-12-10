target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.2.0"

%Unit = type i1
%Bool = type i1
%Byte = type i8
%Word8 = type i8
%Word16 = type i16
%Word32 = type i32
%Word64 = type i64
%Word128 = type i128
%Char8 = type i8
%Char16 = type i16
%Char32 = type i32
%Int8 = type i8
%Int16 = type i16
%Int32 = type i32
%Int64 = type i64
%Int128 = type i128
%Nat8 = type i8
%Nat16 = type i16
%Nat32 = type i32
%Nat64 = type i64
%Nat128 = type i128
%Float16 = type half
%Float32 = type float
%Float64 = type double
%Fixed32 = type i32
%Fixed64 = type i64
%Size = type i64
%Str8 = type [0 x %Char8]
%Str16 = type [0 x %Char16]
%Str32 = type [0 x %Char32]
%__VA_List = type ptr

declare void @llvm.memcpy.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memmove.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memset.p0.i32(ptr, i8, i32, i1)
declare ptr @llvm.stacksave()
declare void @llvm.stackrestore(ptr)

; MODULE: main

; -- print includes --
; from included ctypes64
%Str = type %Str8
%Char = type %Char8
%ConstChar = type %Char
%SignedChar = type %Int8
%UnsignedChar = type %Nat8
%Short = type %Int16
%UnsignedShort = type %Nat16
%Int = type %Int32
%UnsignedInt = type %Nat32
%LongInt = type %Int64
%UnsignedLongInt = type %Nat64
%Long = type %Int64
%UnsignedLong = type %Nat64
%LongLong = type %Int64
%UnsignedLongLong = type %Nat64
%LongLongInt = type %Int64
%UnsignedLongLongInt = type %Nat64
%Float = type %Float32
%Double = type %Float64
%LongDouble = type %Float64
%SizeT = type %UnsignedLongInt
%SSizeT = type %LongInt
%IntPtrT = type %Nat64
%PtrDiffT = type %Int64
%OffT = type %Int64
%USecondsT = type %Nat32
%PIDT = type %Int32
%UIDT = type %Nat32
%GIDT = type %Nat32
; from included string
declare ptr @memset(ptr %mem, %Int %c, %SizeT %n)
declare ptr @memcpy(ptr %dst, ptr %src, %SizeT %len)
declare ptr @memmove(ptr %dst, ptr %src, %SizeT %n)
declare %Int @memcmp(ptr %p0, ptr %p1, %SizeT %num)
declare %SizeT @strlen(ptr %s)
declare %Int @strcmp(ptr %s1, ptr %s2)
declare %Int @strncmp(ptr %s1, ptr %s2, %SizeT %n)
declare ptr @strcpy(ptr %dst, ptr %src)
declare ptr @strncpy(ptr %dst, ptr %src, %SizeT %n)
declare ptr @strcat(ptr %s1, ptr %s2)
declare ptr @strncat(ptr %s1, ptr %s2, %SizeT %n)
declare ptr @strerror(%Int %error)
declare %SizeT @strcspn(ptr %str1, ptr %str2)
; from included stdio
%FILE = type opaque
%FposT = type %Nat8
%CharStr = type %Str
%ConstCharStr = type %CharStr
declare %Int @fclose(ptr %f)
declare %Int @feof(ptr %f)
declare %Int @ferror(ptr %f)
declare %Int @fflush(ptr %f)
declare %Int @fgetpos(ptr %f, ptr %pos)
declare ptr @fopen(ptr %fname, ptr %mode)
declare %SizeT @fread(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare %SizeT @fwrite(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare ptr @freopen(ptr %fname, ptr %mode, ptr %f)
declare %Int @fseek(ptr %f, %LongInt %offset, %Int %whence)
declare %Int @fsetpos(ptr %f, ptr %pos)
declare %LongInt @ftell(ptr %f)
declare %Int @remove(ptr %fname)
declare %Int @rename(ptr %old_filename, ptr %new_filename)
declare void @rewind(ptr %f)
declare void @setbuf(ptr %f, ptr %buf)
declare %Int @setvbuf(ptr %f, ptr %buf, %Int %mode, %SizeT %size)
declare ptr @tmpfile()
declare ptr @tmpnam(ptr %str)
declare %Int @printf(ptr %str, ...)
declare %Int @scanf(ptr %str, ...)
declare %Int @fprintf(ptr %f, ptr %format, ...)
declare %Int @fscanf(ptr %f, ptr %format, ...)
declare %Int @sscanf(ptr %buf, ptr %format, ...)
declare %Int @sprintf(ptr %buf, ptr %format, ...)
declare %Int @snprintf(ptr %buf, %SizeT %size, ptr %format, ...)
declare %Int @vfprintf(ptr %f, ptr %format, %__VA_List %args)
declare %Int @vprintf(ptr %format, %__VA_List %args)
declare %Int @vsprintf(ptr %str, ptr %format, %__VA_List %args)
declare %Int @vsnprintf(ptr %str, %SizeT %n, ptr %format, %__VA_List %args)
declare %Int @__vsnprintf_chk(ptr %dest, %SizeT %len, %Int %flags, %SizeT %dstlen, ptr %format, %__VA_List %arg)
declare %Int @fgetc(ptr %f)
declare %Int @fputc(%Int %char, ptr %f)
declare ptr @fgets(ptr %str, %Int %n, ptr %f)
declare %Int @fputs(ptr %str, ptr %f)
declare %Int @getc(ptr %f)
declare %Int @getchar()
declare %Int @putc(%Int %char, ptr %f)
declare %Int @putchar(%Int %char)
declare %Int @puts(ptr %str)
declare %Int @ungetc(%Int %char, ptr %f)
declare void @perror(ptr %str)
; -- end print includes --
; -- print imports 'main' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'main' --
; -- strings --
@.str1 = private constant [20 x i8] [i8 114, i8 117, i8 110, i8 32, i8 119, i8 114, i8 105, i8 116, i8 101, i8 69, i8 120, i8 97, i8 109, i8 112, i8 108, i8 101, i8 40, i8 41, i8 10, i8 0]
@.str2 = private constant [3 x i8] [i8 119, i8 98, i8 0]
@.str3 = private constant [31 x i8] [i8 101, i8 114, i8 114, i8 111, i8 114, i8 58, i8 32, i8 99, i8 97, i8 110, i8 110, i8 111, i8 116, i8 32, i8 99, i8 114, i8 101, i8 97, i8 116, i8 101, i8 32, i8 102, i8 105, i8 108, i8 101, i8 32, i8 39, i8 37, i8 115, i8 39, i8 0]
@.str4 = private constant [19 x i8] [i8 114, i8 117, i8 110, i8 32, i8 114, i8 101, i8 97, i8 100, i8 69, i8 120, i8 97, i8 109, i8 112, i8 108, i8 101, i8 40, i8 41, i8 10, i8 0]
@.str5 = private constant [3 x i8] [i8 114, i8 98, i8 0]
@.str6 = private constant [29 x i8] [i8 101, i8 114, i8 114, i8 111, i8 114, i8 58, i8 32, i8 99, i8 97, i8 110, i8 110, i8 111, i8 116, i8 32, i8 111, i8 112, i8 101, i8 110, i8 32, i8 102, i8 105, i8 108, i8 101, i8 32, i8 39, i8 37, i8 115, i8 39, i8 0]
@.str7 = private constant [21 x i8] [i8 102, i8 105, i8 108, i8 101, i8 32, i8 34, i8 37, i8 115, i8 34, i8 32, i8 99, i8 111, i8 110, i8 116, i8 97, i8 105, i8 110, i8 115, i8 58, i8 10, i8 0]
@.str8 = private constant [16 x i8] [i8 99, i8 104, i8 117, i8 110, i8 107, i8 46, i8 105, i8 100, i8 58, i8 32, i8 34, i8 37, i8 115, i8 34, i8 10, i8 0]
@.str9 = private constant [18 x i8] [i8 99, i8 104, i8 117, i8 110, i8 107, i8 46, i8 100, i8 97, i8 116, i8 97, i8 58, i8 32, i8 34, i8 37, i8 115, i8 34, i8 10, i8 0]
@.str10 = private constant [21 x i8] [i8 98, i8 105, i8 110, i8 97, i8 114, i8 121, i8 32, i8 102, i8 105, i8 108, i8 101, i8 32, i8 101, i8 120, i8 97, i8 109, i8 112, i8 108, i8 101, i8 10, i8 0]
; -- endstrings --
@filename = internal constant [9 x i8] [i8 102, i8 105, i8 108, i8 101, i8 46, i8 98, i8 105, i8 110, i8 0]
%main_Chunk = type {
	[100 x %Char],
	[1024 x %Char]
}

define internal void @writeExample() {
	%chunk = alloca %main_Chunk, align 1
	%1 = call %Int (ptr, ...) @printf(ptr @.str1)
	%2 = call ptr @fopen(ptr @filename, ptr @.str2)
; if_0
	%3 = icmp eq ptr %2, null
	br %Bool %3, label %then_0, label %endif_0
then_0:
	%4 = call %Int (ptr, ...) @printf(ptr @.str3, ptr @filename)
	ret void
5:
	br label %endif_0
endif_0:
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %chunk, i8 0, %Nat32 1124, i1 0)
	%6 = getelementptr %main_Chunk, ptr %chunk, %Int32 0, %Int32 0
	%7 = getelementptr [100 x %Char], ptr %6, %Int32 0, %Int32 0
	store %Char 105, ptr %7
	%8 = getelementptr %main_Chunk, ptr %chunk, %Int32 0, %Int32 0
	%9 = getelementptr [100 x %Char], ptr %8, %Int32 0, %Int32 1
	store %Char 100, ptr %9
	%10 = getelementptr %main_Chunk, ptr %chunk, %Int32 0, %Int32 1
	%11 = getelementptr [1024 x %Char], ptr %10, %Int32 0, %Int32 0
	store %Char 100, ptr %11
	%12 = getelementptr %main_Chunk, ptr %chunk, %Int32 0, %Int32 1
	%13 = getelementptr [1024 x %Char], ptr %12, %Int32 0, %Int32 1
	store %Char 97, ptr %13
	%14 = getelementptr %main_Chunk, ptr %chunk, %Int32 0, %Int32 1
	%15 = getelementptr [1024 x %Char], ptr %14, %Int32 0, %Int32 2
	store %Char 116, ptr %15
	%16 = getelementptr %main_Chunk, ptr %chunk, %Int32 0, %Int32 1
	%17 = getelementptr [1024 x %Char], ptr %16, %Int32 0, %Int32 3
	store %Char 97, ptr %17
	%18 = call %SizeT @fwrite(ptr %chunk, %SizeT 1124, %SizeT 1, ptr %2)
	%19 = call %Int @fclose(ptr %2)
	ret void
}

define internal void @readExample() {
	%chunk = alloca %main_Chunk, align 1
	%1 = call %Int (ptr, ...) @printf(ptr @.str4)
	%2 = call ptr @fopen(ptr @filename, ptr @.str5)
; if_0
	%3 = icmp eq ptr %2, null
	br %Bool %3, label %then_0, label %endif_0
then_0:
	%4 = call %Int (ptr, ...) @printf(ptr @.str6, ptr @filename)
	ret void
5:
	br label %endif_0
endif_0:
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %chunk, i8 0, %Nat32 1124, i1 0)
	%6 = call %SizeT @fread(ptr %chunk, %SizeT 1124, %SizeT 1, ptr %2)
	%7 = call %Int (ptr, ...) @printf(ptr @.str7, ptr @filename)
	%8 = getelementptr %main_Chunk, ptr %chunk, %Int32 0, %Int32 0
	%9 = call %Int (ptr, ...) @printf(ptr @.str8, ptr %8)
	%10 = getelementptr %main_Chunk, ptr %chunk, %Int32 0, %Int32 1
	%11 = call %Int (ptr, ...) @printf(ptr @.str9, ptr %10)
	%12 = call %Int @fclose(ptr %2)
	ret void
}

define %Int @main() {
	%1 = call %Int (ptr, ...) @printf(ptr @.str10)
	call void @writeExample()
	call void @readExample()
	ret %Int 0
}
