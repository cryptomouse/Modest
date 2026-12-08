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

; MODULE: server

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
; from included socket
%InAddrT = type %Nat32
%InPortT = type %Nat16
%SocklenT = type %Nat32
%SockAddr = type {
	%UnsignedShort,
	[14 x %Char8]
}

%Struct_in_addr = type {
	%InAddrT
}

%SockAddrIn = type {
	%Nat8,
	%Nat8,
	%UnsignedShort,
	%Struct_in_addr,
	[8 x %Nat8]
}

declare %Int @setsockopt(%Int %socket, %Int %level, %Int %option_name, ptr %option_value, %SocklenT %option_len)
%AddressFamily = type %Nat8
declare %InAddrT @inet_addr(ptr %cp)
declare %Int @socket(%AddressFamily %domain, %Int %_type, %Int %protocol)
declare %Int @bind(%Int %socket, ptr %addr, %SocklenT %addrlen)
declare %Int @listen(%Int %socket, %Int %backlog)
declare %Int @connect(%Int %socket, ptr %addr, %SocklenT %addrlen)
declare %SSizeT @send(%Int %socket, ptr %buf, %SizeT %len, %Int %flags)
declare %SSizeT @recv(%Int %socket, ptr %buf, %SizeT %len, %Int %flags)
declare %Int @accept(%Int %socket, ptr %addr, ptr %addrlen)
; -- end print includes --
; -- print imports 'server' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'server' --
; -- strings --
@.str1 = private constant [10 x i8] [i8 102, i8 105, i8 108, i8 101, i8 50, i8 46, i8 116, i8 120, i8 116, i8 0]
@.str2 = private constant [2 x i8] [i8 119, i8 0]
@.str3 = private constant [27 x i8] [i8 91, i8 45, i8 93, i8 32, i8 69, i8 114, i8 114, i8 111, i8 114, i8 32, i8 105, i8 110, i8 32, i8 99, i8 114, i8 101, i8 97, i8 116, i8 105, i8 110, i8 103, i8 32, i8 102, i8 105, i8 108, i8 101, i8 0]
@.str4 = private constant [3 x i8] [i8 37, i8 115, i8 0]
@.str5 = private constant [20 x i8] [i8 91, i8 45, i8 93, i8 32, i8 69, i8 114, i8 114, i8 111, i8 114, i8 32, i8 105, i8 110, i8 32, i8 115, i8 111, i8 99, i8 107, i8 101, i8 116, i8 0]
@.str6 = private constant [27 x i8] [i8 91, i8 43, i8 93, i8 32, i8 83, i8 101, i8 114, i8 118, i8 101, i8 114, i8 32, i8 115, i8 111, i8 99, i8 107, i8 101, i8 116, i8 32, i8 99, i8 114, i8 101, i8 97, i8 116, i8 101, i8 100, i8 10, i8 0]
@.str7 = private constant [10 x i8] [i8 49, i8 50, i8 55, i8 46, i8 48, i8 46, i8 48, i8 46, i8 49, i8 0]
@.str8 = private constant [21 x i8] [i8 91, i8 45, i8 93, i8 32, i8 69, i8 114, i8 114, i8 111, i8 114, i8 32, i8 105, i8 110, i8 32, i8 66, i8 105, i8 110, i8 100, i8 105, i8 110, i8 103, i8 0]
@.str9 = private constant [25 x i8] [i8 91, i8 43, i8 93, i8 32, i8 66, i8 105, i8 110, i8 100, i8 105, i8 110, i8 103, i8 32, i8 83, i8 117, i8 99, i8 99, i8 101, i8 115, i8 115, i8 102, i8 117, i8 108, i8 108, i8 10, i8 0]
@.str10 = private constant [21 x i8] [i8 91, i8 45, i8 93, i8 32, i8 69, i8 114, i8 114, i8 111, i8 114, i8 32, i8 105, i8 110, i8 32, i8 66, i8 105, i8 110, i8 100, i8 105, i8 110, i8 103, i8 0]
@.str11 = private constant [18 x i8] [i8 91, i8 43, i8 93, i8 32, i8 76, i8 105, i8 115, i8 116, i8 101, i8 110, i8 105, i8 110, i8 103, i8 46, i8 46, i8 46, i8 10, i8 0]
@.str12 = private constant [34 x i8] [i8 91, i8 43, i8 93, i8 32, i8 68, i8 97, i8 116, i8 97, i8 32, i8 119, i8 114, i8 105, i8 116, i8 116, i8 101, i8 110, i8 32, i8 105, i8 110, i8 32, i8 116, i8 104, i8 101, i8 32, i8 116, i8 101, i8 120, i8 116, i8 32, i8 102, i8 105, i8 108, i8 101, i8 0]
@.str13 = private constant [22 x i8] [i8 91, i8 45, i8 93, i8 32, i8 67, i8 97, i8 110, i8 110, i8 111, i8 116, i8 32, i8 119, i8 114, i8 105, i8 116, i8 101, i8 32, i8 102, i8 105, i8 108, i8 101, i8 0]
; -- endstrings --
define internal %Bool @writeFile(%Int %sockFd) {
	%buffer = alloca [1024 x %Char8], align 1
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %buffer, i8 0, %Nat32 1024, i1 0)
	%1 = call ptr @fopen(ptr @.str1, ptr @.str2)
; if_0
	%2 = icmp eq ptr %1, null
	br %Bool %2, label %then_0, label %endif_0
then_0:
	call void @perror(ptr @.str3)
	ret %Bool 0
3:
	br label %endif_0
endif_0:
; while_1
	br label %again_1
again_1:
	br %Bool 1, label %body_1, label %break_1
body_1:
	%4 = call %SSizeT @recv(%Int %sockFd, ptr %buffer, %SizeT 1024, %Int 0)
; if_1
	%5 = icmp sle %SSizeT %4, 0
	br %Bool %5, label %then_1, label %endif_1
then_1:
	br label %break_1
6:
	br label %endif_1
endif_1:
	%7 = call %Int (ptr, ptr, ...) @fprintf(ptr %1, ptr @.str4, ptr %buffer)
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %buffer, i8 0, %Nat32 1024, i1 0)
	br label %again_1
break_1:
	ret %Bool 1
}

define %Int @main() {
	%serverAddr = alloca %SockAddrIn, align 4
	%e = alloca %Int, align 4
	%addrSize = alloca %SocklenT, align 4
	%newAddr = alloca %SockAddrIn, align 4
	%1 = call %Int @socket(%AddressFamily 2, %Int 1, %Int 0)
; if_0
	%2 = icmp slt %Int %1, 0
	br %Bool %2, label %then_0, label %endif_0
then_0:
	call void @perror(ptr @.str5)
	call void @exit(%Int 1)
	br label %endif_0
endif_0:
	%3 = call %Int (ptr, ...) @printf(ptr @.str6)
	%4 = call %InAddrT @inet_addr(ptr @.str7)
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %serverAddr, i8 0, %Nat32 16, i1 0)
	%5 = getelementptr %SockAddrIn, ptr %serverAddr, %Int32 0, %Int32 1
	store %AddressFamily 2, ptr %5
	%6 = getelementptr %SockAddrIn, ptr %serverAddr, %Int32 0, %Int32 2
	store %UnsignedShort 8080, ptr %6
	%7 = getelementptr %SockAddrIn, ptr %serverAddr, %Int32 0, %Int32 3
	%8 = getelementptr %Struct_in_addr, ptr %7, %Int32 0, %Int32 0
	store %InAddrT %4, ptr %8
	%9 = call %Int @bind(%Int %1, ptr %serverAddr, %SocklenT 16)
	store %Int %9, ptr %e
; if_1
	%10 = load %Int, ptr %e
	%11 = icmp slt %Int %10, 0
	br %Bool %11, label %then_1, label %endif_1
then_1:
	call void @perror(ptr @.str8)
	call void @exit(%Int 1)
	br label %endif_1
endif_1:
	%12 = call %Int (ptr, ...) @printf(ptr @.str9)
	%13 = call %Int @listen(%Int %1, %Int 10)
	store %Int %13, ptr %e
; if_2
	%14 = load %Int, ptr %e
	%15 = icmp ne %Int %14, 0
	br %Bool %15, label %then_2, label %endif_2
then_2:
	call void @perror(ptr @.str10)
	call void @exit(%Int 1)
	br label %endif_2
endif_2:
	%16 = call %Int (ptr, ...) @printf(ptr @.str11)
	store %SocklenT 16, ptr %addrSize
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %newAddr, i8 0, %Nat32 16, i1 0)
	%17 = call %Int @accept(%Int %1, ptr %newAddr, ptr %addrSize)
	%18 = call %Bool @writeFile(%Int %17)
; if_3
	br %Bool %18, label %then_3, label %else_3
then_3:
	%19 = call %Int (ptr, ...) @printf(ptr @.str12)
	br label %endif_3
else_3:
	call void @perror(ptr @.str13)
	br label %endif_3
endif_3:
	ret %Int 0
}
