target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.0.0"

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
; from included stdlib
declare void @abort()
declare %Int @abs(%Int %x)
declare %Int @atexit(ptr %x)
declare %Double @atof(ptr %nptr)
declare %Int @atoi(ptr %nptr)
declare %LongInt @atol(ptr %nptr)
declare ptr @calloc(%SizeT %num, %SizeT %size)
declare void @exit(%Int %x)
declare void @free(ptr %ptr)
declare ptr @getenv(ptr %name)
declare %LongInt @labs(%LongInt %x)
declare ptr @secure_getenv(ptr %name)
declare ptr @malloc(%SizeT %size)
declare %Int @system(ptr %string)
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
; -- end print includes --
; -- print imports 'main' --

; from import "builtin"

; end from import "builtin"

; from import "table"
%table_Row = type [0 x ptr]
%table_Table = type {
	ptr,
	ptr,
	%Nat32,
	%Nat32,
	%Bool
}

declare void @table_print(ptr %table)

; end from import "table"
; -- end print imports 'main' --
; -- strings --
@.str1 = private constant [2 x i8] [i8 35, i8 0]
@.str2 = private constant [8 x i8] [i8 72, i8 101, i8 97, i8 100, i8 101, i8 114, i8 48, i8 0]
@.str3 = private constant [8 x i8] [i8 72, i8 101, i8 97, i8 100, i8 101, i8 114, i8 49, i8 0]
@.str4 = private constant [2 x i8] [i8 48, i8 0]
@.str5 = private constant [5 x i8] [i8 65, i8 108, i8 101, i8 102, i8 0]
@.str6 = private constant [6 x i8] [i8 66, i8 101, i8 116, i8 104, i8 97, i8 0]
@.str7 = private constant [2 x i8] [i8 49, i8 0]
@.str8 = private constant [6 x i8] [i8 67, i8 108, i8 111, i8 99, i8 107, i8 0]
@.str9 = private constant [6 x i8] [i8 68, i8 101, i8 112, i8 116, i8 104, i8 0]
@.str10 = private constant [2 x i8] [i8 50, i8 0]
@.str11 = private constant [6 x i8] [i8 69, i8 97, i8 114, i8 116, i8 104, i8 0]
@.str12 = private constant [6 x i8] [i8 70, i8 105, i8 103, i8 104, i8 116, i8 0]
@.str13 = private constant [2 x i8] [i8 35, i8 0]
@.str14 = private constant [8 x i8] [i8 72, i8 101, i8 97, i8 100, i8 101, i8 114, i8 48, i8 0]
@.str15 = private constant [8 x i8] [i8 72, i8 101, i8 97, i8 100, i8 101, i8 114, i8 49, i8 0]
@.str16 = private constant [8 x i8] [i8 72, i8 101, i8 97, i8 100, i8 101, i8 114, i8 50, i8 0]
@.str17 = private constant [2 x i8] [i8 48, i8 0]
@.str18 = private constant [5 x i8] [i8 65, i8 108, i8 101, i8 102, i8 0]
@.str19 = private constant [6 x i8] [i8 66, i8 101, i8 116, i8 104, i8 97, i8 0]
@.str20 = private constant [6 x i8] [i8 67, i8 108, i8 111, i8 99, i8 107, i8 0]
@.str21 = private constant [2 x i8] [i8 49, i8 0]
@.str22 = private constant [6 x i8] [i8 68, i8 101, i8 112, i8 116, i8 104, i8 0]
@.str23 = private constant [5 x i8] [i8 69, i8 109, i8 109, i8 97, i8 0]
@.str24 = private constant [5 x i8] [i8 70, i8 114, i8 101, i8 101, i8 0]
@.str25 = private constant [2 x i8] [i8 50, i8 0]
@.str26 = private constant [4 x i8] [i8 73, i8 110, i8 107, i8 0]
@.str27 = private constant [6 x i8] [i8 74, i8 117, i8 108, i8 105, i8 97, i8 0]
@.str28 = private constant [8 x i8] [i8 75, i8 101, i8 121, i8 119, i8 111, i8 114, i8 100, i8 0]
@.str29 = private constant [2 x i8] [i8 51, i8 0]
@.str30 = private constant [6 x i8] [i8 85, i8 108, i8 116, i8 114, i8 97, i8 0]
@.str31 = private constant [6 x i8] [i8 86, i8 105, i8 100, i8 101, i8 111, i8 0]
@.str32 = private constant [5 x i8] [i8 87, i8 111, i8 114, i8 100, i8 0]
@.str33 = private constant [2 x i8] [i8 10, i8 0]
@.str34 = private constant [2 x i8] [i8 10, i8 0]
@.str35 = private constant [2 x i8] [i8 10, i8 0]
@.str36 = private constant [2 x i8] [i8 10, i8 0]
@.str37 = private constant [2 x i8] [i8 10, i8 0]
; -- endstrings --
@table_header0 = internal global [3 x ptr] [
	ptr @.str1,
	ptr @.str2,
	ptr @.str3
]
@tableData0 = internal global [3 x [3 x ptr]] [
	[3 x ptr] [
		ptr @.str4,
		ptr @.str5,
		ptr @.str6
	],
	[3 x ptr] [
		ptr @.str7,
		ptr @.str8,
		ptr @.str9
	],
	[3 x ptr] [
		ptr @.str10,
		ptr @.str11,
		ptr @.str12
	]
]
@table_header1 = internal global [4 x ptr] [
	ptr @.str13,
	ptr @.str14,
	ptr @.str15,
	ptr @.str16
]
@tableData1 = internal global [4 x [4 x ptr]] [
	[4 x ptr] [
		ptr @.str17,
		ptr @.str18,
		ptr @.str19,
		ptr @.str20
	],
	[4 x ptr] [
		ptr @.str21,
		ptr @.str22,
		ptr @.str23,
		ptr @.str24
	],
	[4 x ptr] [
		ptr @.str25,
		ptr @.str26,
		ptr @.str27,
		ptr @.str28
	],
	[4 x ptr] [
		ptr @.str29,
		ptr @.str30,
		ptr @.str31,
		ptr @.str32
	]
]
@table00 = internal global %table_Table {
	ptr null,
	ptr @tableData0,
	%Nat32 3,
	%Nat32 3,
	%Bool 0
}
@table01 = internal global %table_Table {
	ptr @table_header0,
	ptr @tableData0,
	%Nat32 3,
	%Nat32 3,
	%Bool 0
}
@table02 = internal global %table_Table {
	ptr null,
	ptr @tableData0,
	%Nat32 3,
	%Nat32 3,
	%Bool 1
}
@table03 = internal global %table_Table {
	ptr @table_header0,
	ptr @tableData0,
	%Nat32 3,
	%Nat32 3,
	%Bool 1
}
@table10 = internal global %table_Table {
	ptr @table_header1,
	ptr @tableData1,
	%Nat32 4,
	%Nat32 4,
	%Bool 1
}
define %Int32 @main() {
	call void @table_print(ptr @table00)
	%1 = call %Int (ptr, ...) @printf(ptr @.str33)
	call void @table_print(ptr @table01)
	%2 = call %Int (ptr, ...) @printf(ptr @.str34)
	call void @table_print(ptr @table02)
	%3 = call %Int (ptr, ...) @printf(ptr @.str35)
	call void @table_print(ptr @table03)
	%4 = call %Int (ptr, ...) @printf(ptr @.str36)
	call void @table_print(ptr @table10)
	%5 = call %Int (ptr, ...) @printf(ptr @.str37)
	ret %Int32 0
}
