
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
%__VA_List = type i8*
declare void @llvm.memcpy.p0.p0.i32(i8*, i8*, i32, i1)
declare void @llvm.memmove.p0.p0.i32(i8*, i8*, i32, i1)
declare void @llvm.memset.p0.i32(i8*, i8, i32, i1)

declare i8* @llvm.stacksave()

declare void @llvm.stackrestore(i8*)


; MODULE: server

; -- print includes --
; from included ctypes64
%Str = type %Str8;
%Char = type %Char8;
%ConstChar = type %Char;
%SignedChar = type %Int8;
%UnsignedChar = type %Nat8;
%Short = type %Int16;
%UnsignedShort = type %Nat16;
%Int = type %Int32;
%UnsignedInt = type %Nat32;
%LongInt = type %Int64;
%UnsignedLongInt = type %Nat64;
%Long = type %Int64;
%UnsignedLong = type %Nat64;
%LongLong = type %Int64;
%UnsignedLongLong = type %Nat64;
%LongLongInt = type %Int64;
%UnsignedLongLongInt = type %Nat64;
%Float = type %Float32;
%Double = type %Float64;
%LongDouble = type %Float64;
%SizeT = type %UnsignedLongInt;
%SSizeT = type %LongInt;
%IntPtrT = type %Nat64;
%PtrDiffT = type %Int64;
%OffT = type %Int64;
%USecondsT = type %Nat32;
%PIDT = type %Int32;
%UIDT = type %Nat32;
%GIDT = type %Nat32;
; from included stdio
%FILE = type opaque;
%FposT = type %Nat8;
%CharStr = type %Str;
%ConstCharStr = type %CharStr;
declare %Int @fclose(%FILE* %f)
declare %Int @feof(%FILE* %f)
declare %Int @ferror(%FILE* %f)
declare %Int @fflush(%FILE* %f)
declare %Int @fgetpos(%FILE* %f, %FposT* %pos)
declare %FILE* @fopen(%ConstCharStr* %fname, %ConstCharStr* %mode)
declare %SizeT @fread(i8* %buf, %SizeT %size, %SizeT %count, %FILE* %f)
declare %SizeT @fwrite(i8* %buf, %SizeT %size, %SizeT %count, %FILE* %f)
declare %FILE* @freopen(%ConstCharStr* %fname, %ConstCharStr* %mode, %FILE* %f)
declare %Int @fseek(%FILE* %f, %LongInt %offset, %Int %whence)
declare %Int @fsetpos(%FILE* %f, %FposT* %pos)
declare %LongInt @ftell(%FILE* %f)
declare %Int @remove(%ConstCharStr* %fname)
declare %Int @rename(%ConstCharStr* %old_filename, %ConstCharStr* %new_filename)
declare void @rewind(%FILE* %f)
declare void @setbuf(%FILE* %f, %CharStr* %buf)
declare %Int @setvbuf(%FILE* %f, %CharStr* %buf, %Int %mode, %SizeT %size)
declare %FILE* @tmpfile()
declare %CharStr* @tmpnam(%CharStr* %str)
declare %Int @printf(%ConstCharStr* %str, ...)
declare %Int @scanf(%ConstCharStr* %str, ...)
declare %Int @fprintf(%FILE* %f, %Str* %format, ...)
declare %Int @fscanf(%FILE* %f, %ConstCharStr* %format, ...)
declare %Int @sscanf(%ConstCharStr* %buf, %ConstCharStr* %format, ...)
declare %Int @sprintf(%CharStr* %buf, %ConstCharStr* %format, ...)
declare %Int @snprintf(%CharStr* %buf, %SizeT %size, %ConstCharStr* %format, ...)
declare %Int @vfprintf(%FILE* %f, %ConstCharStr* %format, %__VA_List %args)
declare %Int @vprintf(%ConstCharStr* %format, %__VA_List %args)
declare %Int @vsprintf(%CharStr* %str, %ConstCharStr* %format, %__VA_List %args)
declare %Int @vsnprintf(%CharStr* %str, %SizeT %n, %ConstCharStr* %format, %__VA_List %args)
declare %Int @__vsnprintf_chk(%CharStr* %dest, %SizeT %len, %Int %flags, %SizeT %dstlen, %ConstCharStr* %format, %__VA_List %arg)
declare %Int @fgetc(%FILE* %f)
declare %Int @fputc(%Int %char, %FILE* %f)
declare %CharStr* @fgets(%CharStr* %str, %Int %n, %FILE* %f)
declare %Int @fputs(%ConstCharStr* %str, %FILE* %f)
declare %Int @getc(%FILE* %f)
declare %Int @getchar()
declare %Int @putc(%Int %char, %FILE* %f)
declare %Int @putchar(%Int %char)
declare %Int @puts(%ConstCharStr* %str)
declare %Int @ungetc(%Int %char, %FILE* %f)
declare void @perror(%ConstCharStr* %str)
; from included stdlib
declare void @abort()
declare %Int @abs(%Int %x)
declare %Int @atexit(void ()* %x)
declare %Double @atof([0 x %ConstChar]* %nptr)
declare %Int @atoi([0 x %ConstChar]* %nptr)
declare %LongInt @atol([0 x %ConstChar]* %nptr)
declare i8* @calloc(%SizeT %num, %SizeT %size)
declare void @exit(%Int %x)
declare void @free(i8* %ptr)
declare %Str* @getenv(%Str* %name)
declare %LongInt @labs(%LongInt %x)
declare %Str* @secure_getenv(%Str* %name)
declare i8* @malloc(%SizeT %size)
declare %Int @system([0 x %ConstChar]* %string)
; from included socket
%InAddrT = type %Nat32;
%InPortT = type %Nat16;
%SocklenT = type %Nat32;
%SockAddr = type {
	%UnsignedShort,
	[14 x %Char8]
};

%Struct_in_addr = type {
	%InAddrT
};

%SockAddrIn = type {
	%Nat8,
	%Nat8,
	%UnsignedShort,
	%Struct_in_addr,
	[8 x %Nat8]
};

declare %Int @setsockopt(%Int %socket, %Int %level, %Int %option_name, i8* %option_value, %SocklenT %option_len)
%AddressFamily = type %Nat8;
declare %InAddrT @inet_addr([0 x %ConstChar]* %cp)
declare %Int @socket(%AddressFamily %domain, %Int %_type, %Int %protocol)
declare %Int @bind(%Int %socket, %SockAddr* %addr, %SocklenT %addrlen)
declare %Int @listen(%Int %socket, %Int %backlog)
declare %Int @connect(%Int %socket, %SockAddr* %addr, %SocklenT %addrlen)
declare %SSizeT @send(%Int %socket, i8* %buf, %SizeT %len, %Int %flags)
declare %SSizeT @recv(%Int %socket, i8* %buf, %SizeT %len, %Int %flags)
declare %Int @accept(%Int %socket, %SockAddr* %addr, %SocklenT* %addrlen)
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
	br label %.temps
.start:
	%1 = bitcast [1024 x %Char8]* %buffer to i8*
	call void (i8*, i8, i32, i1) @llvm.memset.p0.i32(i8* %1, i8 0, %Nat32 1024, i1 0)
	%2 = call %FILE* @fopen(%ConstCharStr* bitcast ([10 x i8]* @.str1 to [0 x i8]*), %ConstCharStr* bitcast ([2 x i8]* @.str2 to [0 x i8]*))
; if_0
	%3 = icmp eq %FILE* %2, null
	br %Bool %3 , label %then_0, label %endif_0
then_0:
	call void @perror(%ConstCharStr* bitcast ([27 x i8]* @.str3 to [0 x i8]*))
	ret %Bool 0
	br label %endif_0
endif_0:
; while_1
	br label %again_1
again_1:
	br %Bool 1 , label %body_1, label %break_1
body_1:
	%5 = bitcast [1024 x %Char8]* %buffer to i8*
	%6 = call %SSizeT @recv(%Int %sockFd, i8* %5, %SizeT 1024, %Int 0)
; if_1
	%7 = icmp sle %SSizeT %6, 0
	br %Bool %7 , label %then_1, label %endif_1
then_1:
	br label %break_1
	br label %endif_1
endif_1:
	%9 = call %Int (%FILE*, %Str*, ...) @fprintf(%FILE* %2, %Str* bitcast ([3 x i8]* @.str4 to [0 x i8]*), [1024 x %Char8]* %buffer)
	%10 = bitcast [1024 x %Char8]* %buffer to i8*
	call void (i8*, i8, i32, i1) @llvm.memset.p0.i32(i8* %10, i8 0, %Nat32 1024, i1 0)
	br label %again_1
break_1:
	ret %Bool 1
.temps:
	%buffer = alloca [1024 x %Char8], align 1
	br label %.start
}

define %Int @main() {
	br label %.temps
.start:
	%1 = call %Int @socket(%AddressFamily 2, %Int 1, %Int 0)
; if_0
	%2 = icmp slt %Int %1, 0
	br %Bool %2 , label %then_0, label %endif_0
then_0:
	call void @perror(%ConstCharStr* bitcast ([20 x i8]* @.str5 to [0 x i8]*))
	call void @exit(%Int 1)
	br label %endif_0
endif_0:
	%3 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([27 x i8]* @.str6 to [0 x i8]*))
	%4 = call %InAddrT @inet_addr([0 x %ConstChar]* bitcast ([10 x i8]* @.str7 to [0 x i8]*))
	%5 = bitcast %SockAddrIn* %serverAddr to i8*
	call void (i8*, i8, i32, i1) @llvm.memset.p0.i32(i8* %5, i8 0, %Nat32 16, i1 0)
	%6 = getelementptr %SockAddrIn, %SockAddrIn* %serverAddr, %Int32 0, %Int32 1
	store %AddressFamily 2, %Nat8* %6
	%7 = getelementptr %SockAddrIn, %SockAddrIn* %serverAddr, %Int32 0, %Int32 2
	store %UnsignedShort 8080, %UnsignedShort* %7
	%8 = getelementptr %SockAddrIn, %SockAddrIn* %serverAddr, %Int32 0, %Int32 3
	%9 = getelementptr %Struct_in_addr, %Struct_in_addr* %8, %Int32 0, %Int32 0
	store %InAddrT %4, %InAddrT* %9
	%10 = bitcast %SockAddrIn* %serverAddr to i8*
	%11 = bitcast i8* %10 to %SockAddr*
	%12 = call %Int @bind(%Int %1, %SockAddr* %11, %SocklenT 16)
	store %Int %12, %Int* %e
; if_1
	%13 = load %Int, %Int* %e
	%14 = icmp slt %Int %13, 0
	br %Bool %14 , label %then_1, label %endif_1
then_1:
	call void @perror(%ConstCharStr* bitcast ([21 x i8]* @.str8 to [0 x i8]*))
	call void @exit(%Int 1)
	br label %endif_1
endif_1:
	%15 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([25 x i8]* @.str9 to [0 x i8]*))
	%16 = call %Int @listen(%Int %1, %Int 10)
	store %Int %16, %Int* %e
; if_2
	%17 = load %Int, %Int* %e
	%18 = icmp ne %Int %17, 0
	br %Bool %18 , label %then_2, label %endif_2
then_2:
	call void @perror(%ConstCharStr* bitcast ([21 x i8]* @.str10 to [0 x i8]*))
	call void @exit(%Int 1)
	br label %endif_2
endif_2:
	%19 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([18 x i8]* @.str11 to [0 x i8]*))
	store %SocklenT 16, %SocklenT* %addrSize
	%20 = bitcast %SockAddrIn* %newAddr to i8*
	call void (i8*, i8, i32, i1) @llvm.memset.p0.i32(i8* %20, i8 0, %Nat32 16, i1 0)
	%21 = bitcast %SockAddrIn* %newAddr to i8*
	%22 = bitcast i8* %21 to %SockAddr*
	%23 = call %Int @accept(%Int %1, %SockAddr* %22, %SocklenT* %addrSize)
	%24 = call %Bool @writeFile(%Int %23)
; if_3
	br %Bool %24 , label %then_3, label %else_3
then_3:
	%25 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([34 x i8]* @.str12 to [0 x i8]*))
	br label %endif_3
else_3:
	call void @perror(%ConstCharStr* bitcast ([22 x i8]* @.str13 to [0 x i8]*))
	br label %endif_3
endif_3:
	ret %Int 0
.temps:
	%serverAddr = alloca %SockAddrIn, align 4
	%e = alloca %Int, align 4
	%addrSize = alloca %SocklenT, align 4
	%newAddr = alloca %SockAddrIn, align 4
	br label %.start
}


