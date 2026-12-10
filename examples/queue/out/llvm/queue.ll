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

; MODULE: queue

; -- print includes --
; -- end print includes --
; -- print imports 'queue' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'queue' --
; -- strings --
; -- endstrings --
%queue_Queue = type {
	%Nat32,
	%Nat32,
	%Nat32,
	%Nat32
}

define %Bool @queue_init(ptr %q, %Nat32 %capacity) {
; if_0
	%1 = icmp eq %Nat32 %capacity, 0
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret %Bool 0
3:
	br label %4
4:
	; endif_0
	call void @queue_deinit(ptr %q)
	%5 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	store %Nat32 %capacity, ptr %5
	ret %Bool 1
}

define void @queue_deinit(ptr %q) {
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %q, i8 0, %Nat32 16, i1 0)
	ret void
}

define void @queue_clear(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	%2 = load %Nat32, ptr %1
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %q, i8 0, %Nat32 16, i1 0)
	%3 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	store %Nat32 %2, ptr %3
	ret void
}

define %Nat32 @queue_capacity(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	%2 = load %Nat32, ptr %1
	ret %Nat32 %2
}

define %Nat32 @queue_size(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%2 = load %Nat32, ptr %1
	ret %Nat32 %2
}

define %Bool @queue_isEmpty(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%2 = load %Nat32, ptr %1
	%3 = icmp eq %Nat32 %2, 0
	ret %Bool %3
}

define %Bool @queue_isFull(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%2 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	%3 = load %Nat32, ptr %1
	%4 = load %Nat32, ptr %2
	%5 = icmp eq %Nat32 %3, %4
	ret %Bool %5
}

define %Nat32 @queue_getPutPosition(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 2
	%2 = load %Nat32, ptr %1
	%3 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 2
	%4 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	%5 = load %Nat32, ptr %4
	%6 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 2
	%7 = load %Nat32, ptr %6
	%8 = call %Nat32 @next(%Nat32 %5, %Nat32 %7)
	store %Nat32 %8, ptr %3
; if_0
	%9 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%10 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	%11 = load %Nat32, ptr %9
	%12 = load %Nat32, ptr %10
	%13 = icmp ult %Nat32 %11, %12
	br %Bool %13, label %14, label %18
14:
	; then_0
	%15 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%16 = load %Nat32, ptr %15
	%17 = add %Nat32 %16, 1
	store %Nat32 %17, ptr %15
	br label %18
18:
	; endif_0
	ret %Nat32 %2
}

define %Nat32 @queue_getGetPosition(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 3
	%2 = load %Nat32, ptr %1
	%3 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 3
	%4 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	%5 = load %Nat32, ptr %4
	%6 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 3
	%7 = load %Nat32, ptr %6
	%8 = call %Nat32 @next(%Nat32 %5, %Nat32 %7)
	store %Nat32 %8, ptr %3
; if_0
	%9 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%10 = load %Nat32, ptr %9
	%11 = icmp ugt %Nat32 %10, 0
	br %Bool %11, label %12, label %16
12:
	; then_0
	%13 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%14 = load %Nat32, ptr %13
	%15 = sub %Nat32 %14, 1
	store %Nat32 %15, ptr %13
	br label %16
16:
	; endif_0
	ret %Nat32 %2
}

define internal %Nat32 @next(%Nat32 %capacity, %Nat32 %x) {
; if_0
	%1 = add %Nat32 %x, 1
	%2 = icmp ult %Nat32 %1, %capacity
	br %Bool %2, label %3, label %6
3:
	; then_0
	%4 = add %Nat32 %x, 1
	ret %Nat32 %4
5:
	br label %6
6:
	; endif_0
	ret %Nat32 0
}
