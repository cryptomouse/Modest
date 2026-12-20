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

; MODULE: queueWord8

; -- print includes --
; -- end print includes --
; -- print imports 'queueWord8' --

; from import "builtin"

; end from import "builtin"

; from import "queue"
%queue_Queue = type {
	%Nat32,
	%Nat32,
	%Nat32,
	%Nat32
}

declare zeroext %Bool @queue_init(ptr %q, %Nat32 %capacity)
declare void @queue_deinit(ptr %q)
declare void @queue_clear(ptr %q)
declare %Nat32 @queue_capacity(ptr %q)
declare %Nat32 @queue_size(ptr %q)
declare zeroext %Bool @queue_isEmpty(ptr %q)
declare zeroext %Bool @queue_isFull(ptr %q)
declare %Nat32 @queue_getPutPosition(ptr %q)
declare %Nat32 @queue_getGetPosition(ptr %q)

; end from import "queue"
; -- end print imports 'queueWord8' --
; -- strings --
; -- endstrings --
%queueWord8_QueueWord8 = type {
	%queue_Queue,
	ptr
}

define zeroext %Bool @queueWord8_init(ptr %q, ptr %buf, %Nat32 %capacity) {
; if_0
	%1 = icmp eq ptr %buf, null
	%2 = icmp eq %Nat32 %capacity, 0
	%3 = or %Bool %1, %2
	br %Bool %3, label %4, label %6
4:
	; then_0
	ret %Bool 0
5:
	br label %6
6:
	; endif_0
	%7 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 1
	store ptr %buf, ptr %7
	%8 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%9 = call zeroext %Bool @queue_init(ptr %8, %Nat32 %capacity)
	ret %Bool %9
}

define void @queueWord8_deinit(ptr %q) {
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call %Nat32 @queue_capacity(ptr %1)
	%3 = zext %Nat32 %2 to %Size
	%4 = mul %Size %3, 1
	%5 = mul %Size %3, 1
	%6 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 1
	%pdata = load ptr, ptr %6
	%7 = mul %Size %3, 1
	%8 = mul %Size %3, 1
	%9 = mul %Size %3, 1
	%10 = mul %Size %3, 1
	%11 = trunc %Size %10 to %Nat32
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %pdata, i8 0, %Nat32 %11, i1 0)
	%12 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	call void @queue_deinit(ptr %12)
	%13 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 1
	store ptr null, ptr %13
	ret void
}

define %Nat32 @queueWord8_capacity(ptr %q) {
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call %Nat32 @queue_capacity(ptr %1)
	ret %Nat32 %2
}

define %Nat32 @queueWord8_size(ptr %q) {
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call %Nat32 @queue_size(ptr %1)
	ret %Nat32 %2
}

define zeroext %Bool @queueWord8_isFull(ptr %q) {
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call zeroext %Bool @queue_isFull(ptr %1)
	ret %Bool %2
}

define zeroext %Bool @queueWord8_isEmpty(ptr %q) {
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call zeroext %Bool @queue_isEmpty(ptr %1)
	ret %Bool %2
}

define zeroext %Bool @queueWord8_put(ptr %q, %Word8 zeroext %b) {
; if_0
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call zeroext %Bool @queue_isFull(ptr %1)
	br %Bool %2, label %3, label %5
3:
	; then_0
	ret %Bool 0
4:
	br label %5
5:
	; endif_0
	%6 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%p = call %Nat32 @queue_getPutPosition(ptr %6)
	%7 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 1
	%8 = load ptr, ptr %7
	%9 = bitcast %Nat32 %p to %Nat32
	%10 = getelementptr [0 x %Word8], ptr %8, %Int32 0, %Nat32 %9
	store %Word8 %b, ptr %10
	ret %Bool 1
}

define zeroext %Bool @queueWord8_get(ptr %q, ptr %b) {
; if_0
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call zeroext %Bool @queue_isEmpty(ptr %1)
	br %Bool %2, label %3, label %5
3:
	; then_0
	ret %Bool 0
4:
	br label %5
5:
	; endif_0
	%6 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%g = call %Nat32 @queue_getGetPosition(ptr %6)
	%7 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 1
	%8 = load ptr, ptr %7
	%9 = bitcast %Nat32 %g to %Nat32
	%10 = getelementptr [0 x %Word8], ptr %8, %Int32 0, %Nat32 %9
	%11 = load %Word8, ptr %10
	store %Word8 %11, ptr %b
	ret %Bool 1
}

define %Nat32 @queueWord8_read(ptr %q, ptr %data, %Nat32 %len) {
	%n = alloca %Nat32, align 4
	%x = alloca %Word8, align 1
	store %Nat32 0, ptr %n
; while_1
	br label %1
1:
	; again_1
	%2 = load %Nat32, ptr %n
	%3 = icmp ult %Nat32 %2, %len
	br %Bool %3, label %4, label %16
4:
	; body_1
	store %Word8 0, ptr %x
; if_0
	%5 = call zeroext %Bool @queueWord8_get(ptr %q, ptr %x)
	%6 = xor %Bool %5, 1
	br %Bool %6, label %7, label %9
7:
	; then_0
	br label %16
8:
	br label %9
9:
	; endif_0
	%10 = load %Nat32, ptr %n
	%11 = bitcast %Nat32 %10 to %Nat32
	%12 = getelementptr [0 x %Word8], ptr %data, %Int32 0, %Nat32 %11
	%13 = load %Word8, ptr %x
	store %Word8 %13, ptr %12
	%14 = load %Nat32, ptr %n
	%15 = add %Nat32 %14, 1
	store %Nat32 %15, ptr %n
	br label %1
16:
	; break_1
	%17 = load %Nat32, ptr %n
	ret %Nat32 %17
}

define %Nat32 @queueWord8_write(ptr %q, ptr %data, %Nat32 %len) {
	%n = alloca %Nat32, align 4
	store %Nat32 0, ptr %n
; while_1
	br label %1
1:
	; again_1
	%2 = load %Nat32, ptr %n
	%3 = icmp ult %Nat32 %2, %len
	br %Bool %3, label %4, label %15
4:
	; body_1
	%5 = load %Nat32, ptr %n
	%6 = bitcast %Nat32 %5 to %Nat32
	%7 = getelementptr [0 x %Word8], ptr %data, %Int32 0, %Nat32 %6
	%x = load %Word8, ptr %7
; if_0
	%8 = call zeroext %Bool @queueWord8_put(ptr %q, %Word8 zeroext %x)
	%9 = xor %Bool %8, 1
	br %Bool %9, label %10, label %12
10:
	; then_0
	br label %15
11:
	br label %12
12:
	; endif_0
	%13 = load %Nat32, ptr %n
	%14 = add %Nat32 %13, 1
	store %Nat32 %14, ptr %n
	br label %1
15:
	; break_1
	%16 = load %Nat32, ptr %n
	ret %Nat32 %16
}

define void @queueWord8_clear(ptr %q) {
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call %Nat32 @queue_capacity(ptr %1)
	%3 = zext %Nat32 %2 to %Size
	%4 = mul %Size %3, 1
	%5 = mul %Size %3, 1
	%6 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 1
	%pdata = load ptr, ptr %6
	%7 = mul %Size %3, 1
	%8 = mul %Size %3, 1
	%9 = mul %Size %3, 1
	%10 = mul %Size %3, 1
	%11 = trunc %Size %10 to %Nat32
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %pdata, i8 0, %Nat32 %11, i1 0)
	%12 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	call void @queue_clear(ptr %12)
	ret void
}
